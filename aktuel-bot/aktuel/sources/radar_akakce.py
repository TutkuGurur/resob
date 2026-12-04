"""Radar: Akakçe'de fiyatı gerçekten düşen ürünleri bulur.

1. akakce.com/fiyati-dusen-urunler/?p=N listesinden düşüş yüzdesiyle adayları toplar.
2. Ürün sayfasında Akakçe'nin fiyat geçmişi notuna bakar: "Bu ürün son 1 ay içinde daha
   düşük fiyat gördü" yazıyorsa düşüş sahtedir (önce zam, sonra "indirim"), elenir.
3. Pazaryeri tekliflerinden (Trendyol, Hepsiburada, Amazon, N11 ...) en ucuzunu seçer ve
   Akakçe yönlendirmesinden gerçek ürün linkini çıkarır.
"""
from __future__ import annotations

import html as htmlmod
import logging
import re
import statistics
import time
from dataclasses import dataclass, field
from datetime import date, timedelta
from urllib.parse import parse_qsl, urlencode, urlparse, urlunparse

from bs4 import BeautifulSoup

from ..http import get, get_text
from .akakce import BASE, _islands

log = logging.getLogger("aktuel")

FAKE_DROP_NOTE = "daha düşük fiyat gördü"


@dataclass
class Offer:
    marketplace: str      # "Trendyol", "Hepsiburada", "Amazon Türkiye", "N11" ...
    price: float
    ship: float
    redirect: str         # Akakçe yönlendirme yolu (/r/?pr=..&vd=..&pg=..)
    url: str | None = None


@dataclass
class Deal:
    id: str               # Akakçe ürün kodu
    name: str
    brand: str
    drop_pct: int         # Akakçe listesindeki düşüş yüzdesi
    page_url: str
    image_url: str | None = None
    offers: list[Offer] = field(default_factory=list)
    best: Offer | None = None
    note: str = ""        # Akakçe fiyat geçmişi notu
    history: list = field(default_factory=list)   # [(date, en düşük fiyat)] günlük
    original_price: float | None = None          # sepette indirim öncesi fiyat
    coupon: str | None = None                    # kupon kodu (varsa)
    campaign: str = ""                           # "Sepette %10 ↓" gibi
    kind: str = "radar"                          # "radar" | "sepet"
    category: str = ""                           # Akakçe kategori kısa adı (ör. "robot-supurge")

    # --- fiyat geçmişinden hesaplananlar ---------------------------------------
    def typical(self, days: int = 60) -> float | None:
        """Son N günün (bugün hariç) ortanca fiyatı: 'genelde' fiyat."""
        past = [p for d, p in self.history[-days - 1:-1]]
        return statistics.median(past) if len(past) >= 10 else None

    def lowest_days(self, price: float, tol: float = 0.0) -> int:
        """Bu fiyat son kaç günün en düşüğü (geçmişte daha ucuzu görülene kadar geriye sayar).
        tol=0.03: fiyat geçmişteki en düşükten en fazla %3 yüksekse yine 'dipte' sayılır."""
        n = 0
        for d, p in reversed(self.history[:-1]):
            if price > p * (1 + tol) + 0.01:
                break
            n += 1
        return n


def _price(text: str) -> float:
    t = re.sub(r"[^\d,]", "", text).replace(",", ".")
    try:
        return float(t)
    except ValueError:
        return 0.0


def list_candidates(pages: int, min_drop: int, sleep: float = 1.0) -> list[Deal]:
    out: dict[str, Deal] = {}
    for pg in range(1, pages + 1):
        try:
            soup = BeautifulSoup(get_text(f"{BASE}/fiyati-dusen-urunler/?p={pg}"), "html.parser")
        except Exception as e:
            log.warning("  radar listesi sayfa %d alınamadı: %s", pg, e)
            continue
        for li in soup.select("li[data-pr]"):
            a, pct, h3 = li.find("a"), li.select_one(".ps_v9 i"), li.select_one("h3")
            if not (a and pct and h3):
                continue
            drop = int(re.sub(r"\D", "", pct.get_text()) or 0)
            if drop < min_drop or li["data-pr"] in out:
                continue
            img = li.find("img")
            src = img.get("src") if img else None
            out[li["data-pr"]] = Deal(
                id=li["data-pr"], name=h3.get_text(strip=True), brand=li.get("data-mk", ""),
                drop_pct=drop, page_url=BASE + a["href"], category=a["href"].strip("/").split("/")[0],
                image_url=("https:" + src) if src and src.startswith("//") else src,
            )
        time.sleep(sleep)
    return sorted(out.values(), key=lambda d: -d.drop_pct)


def category_rank(category: str, priority: list[str], block: list[str]) -> int | None:
    """Kitleye uygunluk: None = elenir, 0 = öncelikli (ev/market/bakım), 1 = diğer.
    Eşleşme kelime bazlı ("oyun" "oyuncak"ı elemesin): kategori kelimesi anahtarla aynıysa,
    6+ harfli anahtarla başlıyorsa ya da tireli anahtar kategoride geçiyorsa."""
    c = category.lower()
    words = c.split("-")

    def hit(k: str) -> bool:
        return ("-" in k and k in c) or any(w == k or (len(k) >= 6 and w.startswith(k)) for w in words)

    if any(hit(k) for k in block):
        return None
    return 0 if any(hit(k) for k in priority) else 1


def inspect(deal: Deal, marketplaces: list[str]) -> Deal:
    """Ürün sayfasından fiyat geçmişi notunu ve pazaryeri tekliflerini doldurur."""
    page = get_text(deal.page_url)
    m = re.search(r'class="tool-tip[^"]*"><b>[^<]*</b><span>(.*?)</span>', page)
    deal.note = re.sub(r"<[^>]+>", "", m.group(1)) if m else ""
    hist = re.search(r'id="priceTitle" data-u="([^"]+)"', page)
    if hist:
        try:
            deal.history = fetch_history(hist.group(1))
        except Exception as e:
            log.warning("  fiyat geçmişi alınamadı: %s", e)
    og = re.search(r'<meta property="og:image" content="([^"]+)"', page)
    if og:  # büyük ürün resmi (listedeki küçük resim yerine)
        deal.image_url = og.group(1)
    offers: list[Offer] = []
    for isl in _islands(page):
        for pg in isl.get("initialPgList") or []:
            vd = pg.get("vdName") or ""
            f = re.search(r"f=([^&]+)", pg.get("url") or "")
            if not f:
                continue
            redirect = htmlmod.unescape(f.group(1)).replace("%2f", "/").replace("%3f", "?") \
                .replace("%3d", "=").replace("%26", "&")
            offers.append(Offer(vd, float(pg.get("price") or 0), float(pg.get("shipPrice") or 0), redirect))
            if not deal.image_url and pg.get("imageUrl"):
                deal.image_url = pg["imageUrl"]
    for isl in _islands(page):
        spot = isl.get("spotPg")
        if isinstance(spot, dict) and spot.get("price"):
            camp = spot.get("campaign") or {}
            deal.campaign = camp.get("text") or ""
            deal.coupon = camp.get("couponCode") or None
            deal.original_price = float(spot["originalPrice"]) if spot.get("originalPrice") else None
            f = (spot.get("params") or {}).get("f")
            if f and deal.kind == "sepet":
                red = htmlmod.unescape(f).replace("%2f", "/").replace("%3f", "?").replace("%3d", "=").replace("%26", "&")
                deal.best = Offer(spot.get("vdName") or "", float(spot["price"]), float(spot.get("shipPrice") or 0), red)
            break
    deal.offers = offers
    if deal.kind == "sepet":
        return deal
    allowed = [o for o in offers if o.price > 0 and any(mp.lower() in o.marketplace.lower() for mp in marketplaces)]
    if allowed:
        deal.best = min(allowed, key=lambda o: o.price + o.ship)
    return deal


def is_real_deal(deal: Deal) -> bool:
    return FAKE_DROP_NOTE not in deal.note


_DROP_PARAMS = re.compile(r"^(utm_|gclid|fbclid|boutiqueId$|adjust_|aff|ref$|tag$)", re.I)


def clean_url(url: str) -> str:
    """İzleme parametrelerini atar; Amazon linkini /dp/ASIN biçimine indirir."""
    p = urlparse(url)
    if "amazon." in p.netloc:
        m = re.search(r"/(?:dp|gp/product)/([A-Z0-9]{10})", p.path)
        if m:
            return f"https://{p.netloc}/dp/{m.group(1)}"
    q = [(k, v) for k, v in parse_qsl(p.query) if not _DROP_PARAMS.match(k)]
    return urlunparse(p._replace(query=urlencode(q)))


def resolve_link(offer: Offer) -> str | None:
    """Akakçe yönlendirme sayfasından pazaryerindeki gerçek ürün linkini çıkarır."""
    try:
        page = get_text(BASE + offer.redirect)
    except Exception as e:
        log.warning("  link çözülemedi: %s", e)
        return None
    m = re.search(r"url=(https?://[^\"'<> ]+)", page)
    if not m:
        return None
    offer.url = clean_url(htmlmod.unescape(m.group(1)))
    return offer.url


def decode_history(data: str, today: date | None = None) -> list:
    """Akakçe grafik verisini [(tarih, fiyat TL)] listesine çevirir (son eleman bugün).
    Biçim: fiyatlar kuruş*100, '.' bir önceki günün tekrarı, 'nK' K tekrar, 'vK' K boş gün."""
    today = today or date.today()
    data = re.sub(r"n(\d+)", lambda m: "." * int(m.group(1)), data)
    data = re.sub(r"v(\d+)", lambda m: "," * int(m.group(1)), data)
    data = data.replace("#", "")
    parts = []
    for item in data.split(","):
        p = item.replace(".", "")
        parts.append(",".join([p] * (1 + item.count("."))) if p else "")
    vals = ",".join(parts).split(",")[::-1]
    out = [(today - timedelta(days=i), int(v) / 100) for i, v in enumerate(vals) if v]
    return out[::-1]


def fetch_history(graph_url: str) -> list:
    r = get(graph_url + ":s", headers={"Referer": BASE + "/"})
    m = re.search(r"_PRGJ='([^']*)'", r.text)
    return decode_history(m.group(1)) if m else []


def is_real_deal_by_history(deal: Deal, price: float, min_low_days: int, min_drop: float) -> bool:
    """Gerçek fırsat: fiyat en az N günün en düşüğü VE 'genelde' fiyatın en az %X altında."""
    typ = deal.typical()
    if not deal.history or typ is None:
        return is_real_deal(deal)
    return deal.lowest_days(price, 0.03) >= min_low_days and price <= typ * (1 - min_drop / 100)


def list_basket_candidates(pages: int, sleep: float = 1.0) -> list[Deal]:
    """akakce.com/sepette-indirimle-en-ucuz: sepette indirimli / kuponlu ürünler."""
    out: dict[str, Deal] = {}
    for pg in range(1, pages + 1):
        try:
            soup = BeautifulSoup(get_text(f"{BASE}/sepette-indirimle-en-ucuz/?p={pg}"), "html.parser")
        except Exception as e:
            log.warning("  sepet listesi sayfa %d alınamadı: %s", pg, e)
            continue
        for li in soup.select("li[data-pr]"):
            a, h3 = li.find("a"), li.select_one("h3")
            if not (a and h3) or li["data-pr"] in out:
                continue
            badge = li.select_one(".hpl_badge")
            out[li["data-pr"]] = Deal(
                id=li["data-pr"], name=h3.get_text(strip=True), brand=li.get("data-mk", ""),
                drop_pct=0, page_url=BASE + a["href"], kind="sepet",
                campaign=badge.get_text(" ", strip=True).replace("↓", "").strip() if badge else "",
            )
        time.sleep(sleep)
    return list(out.values())
