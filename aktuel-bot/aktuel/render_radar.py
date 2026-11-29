"""Radar hikâye görseli (1080x1920)."""
from __future__ import annotations

from datetime import date

from PIL import Image, ImageDraw, ImageFilter, ImageOps

from .render import STORY_SIZE, _font, _hex
from .render_compare import _wrap, date_tr, tl

BG_TOP, BG_BOTTOM = (6, 46, 56), (3, 16, 24)
TEAL = (45, 212, 191)
ACCENT = (255, 214, 0)
WHITE = (255, 255, 255)
MUTED = (160, 200, 205)

MARKETPLACE_STYLE = {
    "trendyol": ("Trendyol", "#F27A1A", "#FFFFFF"),
    "hepsiburada": ("Hepsiburada", "#FF6000", "#FFFFFF"),
    "amazon": ("Amazon", "#232F3E", "#FF9900"),
    "n11": ("n11", "#5B2C8F", "#FFFFFF"),
}


def marketplace_style(name: str):
    n = name.lower()
    for k, v in MARKETPLACE_STYLE.items():
        if k in n:
            return v
    return (name, "#334155", "#FFFFFF")


def _bg(size):
    w, h = size
    col = Image.new("RGB", (1, h))
    for y in range(h):
        t = y / (h - 1)
        col.putpixel((0, y), tuple(int(BG_TOP[i] * (1 - t) + BG_BOTTOM[i] * t) for i in range(3)))
    im = col.resize(size)
    # radar halkaları
    rings = Image.new("L", size, 0)
    d = ImageDraw.Draw(rings)
    cx, cy = w // 2, int(h * 0.30)
    for r in range(180, 1400, 170):
        d.ellipse((cx - r, cy - r, cx + r, cy + r), outline=38, width=3)
    d.line((cx, cy - 1400, cx, cy + 1400), fill=22, width=2)
    d.line((cx - 1400, cy, cx + 1400, cy), fill=22, width=2)
    im.paste(Image.new("RGB", size, TEAL), (0, 0), rings)
    return im


def _radar_icon(d: ImageDraw.ImageDraw, x: int, y: int, r: int):
    for k in (1.0, 0.66, 0.33):
        rr = int(r * k)
        d.ellipse((x - rr, y - rr, x + rr, y + rr), outline=TEAL, width=5)
    d.pieslice((x - r, y - r, x + r, y + r), -90, -40, fill=TEAL)
    d.ellipse((x - 7, y - 7, x + 7, y + 7), fill=WHITE)


def render_story(deal, img: Image.Image | None, idx: int, total: int, today: date, handle: str,
                 keyword: str = "RADAR") -> Image.Image:
    W, H = STORY_SIZE
    c = _bg(STORY_SIZE)
    d = ImageDraw.Draw(c)

    # başlık (Instagram arayüzü üstte ~200 px kaplar)
    top = 215
    _radar_icon(d, 112, top + 45, 44)
    d.text((180, top + 18), "RADAR", font=_font("ExtraBold", 64), fill=WHITE, anchor="lm")
    d.text((182, top + 78), "Fiyatı gerçekten düşen ürün", font=_font("SemiBold", 30), fill=MUTED, anchor="lm")
    d.rounded_rectangle((W - 190, top + 20, W - 60, top + 72), 26, outline=TEAL, width=3)
    d.text((W - 125, top + 46), f"{idx}/{total}", font=_font("Bold", 30), fill=WHITE, anchor="mm")

    # ürün kartı
    card = (60, top + 140, W - 60, top + 140 + 640)
    d.rounded_rectangle(card, 40, fill=WHITE)
    if img is not None:
        im = ImageOps.contain(img.convert("RGBA"), (card[2] - card[0] - 80, card[3] - card[1] - 80), Image.LANCZOS)
        c.paste(im, (card[0] + (card[2] - card[0] - im.width) // 2, card[1] + (card[3] - card[1] - im.height) // 2), im)
    # düşüş rozeti kartın köşesinde
    badge = f"%{deal.drop_pct} DÜŞTÜ"
    fb = _font("ExtraBold", 40)
    bw = d.textlength(badge, font=fb) + 56
    d.rounded_rectangle((card[2] - bw - 24, card[1] + 24, card[2] - 24, card[1] + 96), 36, fill=(220, 38, 38))
    d.text((card[2] - 24 - bw / 2, card[1] + 60), badge, font=fb, fill=WHITE, anchor="mm")

    y = card[3] + 40
    f_title = _font("ExtraBold", 48)
    for line in _wrap(d, deal.name, f_title, W - 120, 2):
        d.text((60, y), line, font=f_title, fill=WHITE)
        y += 60
    y += 20

    # fiyat + pazaryeri
    best = deal.best
    price = tl(best.price)
    d.text((60, y), price, font=_font("ExtraBold", 96), fill=ACCENT)
    name, bg, fg = marketplace_style(best.marketplace)
    f_mp = _font("Bold", 38)
    mw = d.textlength(name, font=f_mp) + 60
    d.rounded_rectangle((W - 60 - mw, y + 18, W - 60, y + 96), 22, fill=_hex(bg))
    d.text((W - 60 - mw / 2, y + 57), name, font=f_mp, fill=_hex(fg), anchor="mm")
    y += 130
    d.text((60, y), "✓ Son 1 ayın en düşük fiyatı".replace("✓ ", ""), font=_font("Bold", 36), fill=TEAL)
    if best.ship:
        d.text((W - 60, y + 4), f"+{tl(best.ship)} kargo", font=_font("SemiBold", 28), fill=MUTED, anchor="ra")

    # çağrı kutusu (alttaki ~250 px Instagram arayüzü)
    cta_top = H - 520
    d.rounded_rectangle((60, cta_top, W - 60, cta_top + 210), 36, fill=TEAL)
    d.text((W / 2, cta_top + 62), "Linki almak için", font=_font("Bold", 40), fill=BG_BOTTOM, anchor="mm")
    d.text((W / 2, cta_top + 128), f"bu hikâyeye  {keyword}  yaz", font=_font("ExtraBold", 54),
           fill=BG_BOTTOM, anchor="mm")
    d.text((W / 2, cta_top + 182), "DM'den hemen gönderelim", font=_font("SemiBold", 30), fill=BG_BOTTOM, anchor="mm")
    foot = f"{date_tr(today)} · Fiyatlar değişebilir · Kaynak: akakce.com"
    d.text((W / 2, cta_top + 250), foot, font=_font("SemiBold", 22), fill=MUTED, anchor="mm")
    if handle:
        d.text((W / 2, cta_top + 286), f"@{handle}", font=_font("Bold", 28), fill=WHITE, anchor="mm")
    return c


# ---------------------------------------------------------------------------
# Fiyat geçmişi grafikli kartlar
# ---------------------------------------------------------------------------
RED = (239, 68, 68)
GREEN = (34, 197, 94)
PANEL = (10, 40, 50)


def _short_tl(v: float) -> str:
    s = f"{v:,.0f}".replace(",", ".")
    return f"{s} TL"


def draw_chart(c: Image.Image, box, history, days: int = 90, upto: float | None = None):
    """Son N günün fiyat çizgisi; bugün kırmızı nokta, en düşük/en yüksek etiketli.
    upto (0-1): animasyon için çizginin ne kadarının çizileceği (None = tamamı)."""
    x0, y0, x1, y1 = box
    d = ImageDraw.Draw(c)
    d.rounded_rectangle(box, 28, fill=PANEL)
    pts = history[-days:]
    if len(pts) < 2:
        return
    title = f"SON {len(pts)} GÜN FİYAT GEÇMİŞİ"
    d.text((x0 + 30, y0 + 22), title, font=_font("Bold", 26), fill=MUTED)
    prices = [p for _, p in pts]
    lo, hi = min(prices), max(prices)
    if hi - lo < 1:
        hi = lo + 1
    left, right = x0 + 190, x1 - 40
    top, bottom = y0 + 75, y1 - 55
    def xy(i, p):
        return (left + (right - left) * i / (len(pts) - 1), bottom - (bottom - top) * (p - lo) / (hi - lo))
    # yatay kılavuzlar + etiketler
    f_lab = _font("SemiBold", 24)
    for v in (hi, (hi + lo) / 2, lo):
        yy = bottom - (bottom - top) * (v - lo) / (hi - lo)
        d.line((left, yy, right, yy), fill=(40, 80, 90), width=2)
        d.text((left - 16, yy), _short_tl(v), font=f_lab, fill=MUTED, anchor="rm")
    line = [xy(i, p) for i, p in enumerate(prices)]
    if upto is not None and upto < 1:
        line = line[:max(2, int(len(line) * upto))]
    # alan dolgusu
    poly = line + [(line[-1][0], bottom), (left, bottom)]
    fill = Image.new("RGBA", c.size, (0, 0, 0, 0))
    ImageDraw.Draw(fill).polygon(poly, fill=TEAL + (45,))
    c.paste(fill, (0, 0), fill)
    d.line(line, fill=TEAL, width=5, joint="curve")
    cx, cy = line[-1]
    if upto is None or upto >= 1:
        d.ellipse((cx - 13, cy - 13, cx + 13, cy + 13), fill=RED, outline=WHITE, width=4)
    d.text((left, bottom + 14), pts[0][0].strftime("%d.%m"), font=f_lab, fill=MUTED)
    d.text((right, bottom + 14), "Bugün", font=f_lab, fill=WHITE, anchor="ra")


def _product_card(c, img, box):
    d = ImageDraw.Draw(c)
    d.rounded_rectangle(box, 36, fill=WHITE)
    if img is not None:
        im = ImageOps.contain(img.convert("RGBA"), (box[2] - box[0] - 60, box[3] - box[1] - 50), Image.LANCZOS)
        c.paste(im, (box[0] + (box[2] - box[0] - im.width) // 2, box[1] + (box[3] - box[1] - im.height) // 2), im)


def _header(d, top, idx, total, title, subtitle):
    _radar_icon(d, 112, top + 45, 44)
    d.text((180, top + 18), title, font=_font("ExtraBold", 60), fill=WHITE, anchor="lm")
    d.text((182, top + 76), subtitle, font=_font("SemiBold", 28), fill=MUTED, anchor="lm")
    W = STORY_SIZE[0]
    d.rounded_rectangle((W - 190, top + 20, W - 60, top + 72), 26, outline=TEAL, width=3)
    d.text((W - 125, top + 46), f"{idx}/{total}", font=_font("Bold", 30), fill=WHITE, anchor="mm")


def _badge(d, xy, text, bg, fg=WHITE, size=34):
    f = _font("ExtraBold", size)
    w = d.textlength(text, font=f) + 44
    x, y = xy
    d.rounded_rectangle((x, y, x + w, y + size + 30), (size + 30) // 2, fill=bg)
    d.text((x + w / 2, y + (size + 30) / 2), text, font=f, fill=fg, anchor="mm")
    return x + w


def _cta(c, d, keyword, today, handle):
    W, H = STORY_SIZE
    cta_top = H - 520
    d.rounded_rectangle((60, cta_top, W - 60, cta_top + 210), 36, fill=TEAL)
    d.text((W / 2, cta_top + 62), "Linki almak için", font=_font("Bold", 40), fill=BG_BOTTOM, anchor="mm")
    d.text((W / 2, cta_top + 128), f"bu hikâyeye  {keyword}  yaz", font=_font("ExtraBold", 54),
           fill=BG_BOTTOM, anchor="mm")
    d.text((W / 2, cta_top + 182), "DM'den hemen gönderelim", font=_font("SemiBold", 30), fill=BG_BOTTOM, anchor="mm")
    d.text((W / 2, cta_top + 250), f"{date_tr(today)} · Fiyatlar değişebilir · Kaynak: akakce.com",
           font=_font("SemiBold", 22), fill=MUTED, anchor="mm")
    if handle:
        d.text((W / 2, cta_top + 286), f"@{handle}", font=_font("Bold", 28), fill=WHITE, anchor="mm")


def render_radar_chart(deal, img, idx, total, today, handle, keyword="RADAR", ad_label=""):
    """Radar kartı: ürün + fiyat geçmişi grafiği + genelde/bugün fiyatı."""
    W, H = STORY_SIZE
    c = _bg(STORY_SIZE)
    d = ImageDraw.Draw(c)
    top = 205
    _header(d, top, idx, total, "RADAR", "Fiyatı gerçekten düşen ürün")
    if ad_label:
        d.text((W - 60, top + 100), ad_label, font=_font("Bold", 24), fill=MUTED, anchor="ra")
    _product_card(c, img, (60, top + 125, W - 60, top + 505))
    best = deal.best
    typ = deal.typical()
    drop = round((1 - best.price / typ) * 100) if typ else deal.drop_pct
    if drop > 0:
        _badge(d, (84, top + 145), f"-%{drop}", RED, size=38)
    draw_chart(c, (60, top + 525, W - 60, top + 805), deal.history)
    y = top + 830
    for line in _wrap(d, deal.name, _font("ExtraBold", 44), W - 120, 2):
        d.text((60, y), line, font=_font("ExtraBold", 44), fill=WHITE)
        y += 54
    y += 8
    if typ and typ > best.price:
        g = f"Genelde {tl(typ)}"
        fg = _font("SemiBold", 34)
        d.text((60, y + 4), g, font=fg, fill=MUTED)
        gw = d.textlength(g, font=fg)
        d.line((60 + d.textlength('Genelde ', font=fg), y + 24, 60 + gw, y + 24), fill=RED, width=4)
    name, bg, fg2 = marketplace_style(best.marketplace)
    f_mp = _font("Bold", 34)
    mw = d.textlength(name, font=f_mp) + 50
    d.rounded_rectangle((W - 60 - mw, y, W - 60, y + 60), 20, fill=_hex(bg))
    d.text((W - 60 - mw / 2, y + 30), name, font=f_mp, fill=_hex(fg2), anchor="mm")
    y += 62
    d.text((60, y), tl(best.price), font=_font("ExtraBold", 92), fill=ACCENT)
    y += 112
    exact = deal.lowest_days(best.price) if deal.history else 0
    near = deal.lowest_days(best.price, 0.03) if deal.history else 0
    if exact >= 30:
        label = f"Son {exact} günün en düşük fiyatı"
    elif near >= 30:
        label = f"Son {near} günün en ucuz seviyesinde"
    else:
        label = "Genelde satıldığı fiyatın altında"
    d.text((60, y), label, font=_font("Bold", 34), fill=GREEN)
    _cta(c, d, keyword, today, handle)
    return c


def render_basket(deal, img, idx, total, today, handle, keyword="RADAR", ad_label=""):
    """Sepet kartı: normalde X → (kod ile) sepette Y."""
    W, H = STORY_SIZE
    c = _bg(STORY_SIZE)
    d = ImageDraw.Draw(c)
    top = 205
    _header(d, top, idx, total, "SEPETTE İNDİRİM", "Kodla ya da sepette ekstra indirim")
    if ad_label:
        d.text((W - 60, top + 100), ad_label, font=_font("Bold", 24), fill=MUTED, anchor="ra")
    _product_card(c, img, (60, top + 125, W - 60, top + 620))
    best = deal.best
    y = top + 650
    for line in _wrap(d, deal.name, _font("ExtraBold", 46), W - 120, 2):
        d.text((60, y), line, font=_font("ExtraBold", 46), fill=WHITE)
        y += 56
    y += 16
    orig = deal.original_price or best.price
    f_old = _font("Bold", 44)
    old = f"Normalde {tl(orig)}"
    d.text((60, y), old, font=f_old, fill=MUTED)
    ow = d.textlength(old, font=f_old)
    d.line((60 + d.textlength('Normalde ', font=f_old), y + 28, 60 + ow, y + 28), fill=RED, width=5)
    name, bg, fg2 = marketplace_style(best.marketplace)
    f_mp = _font("Bold", 34)
    mw = d.textlength(name, font=f_mp) + 50
    d.rounded_rectangle((W - 60 - mw, y - 4, W - 60, y + 56), 20, fill=_hex(bg))
    d.text((W - 60 - mw / 2, y + 26), name, font=f_mp, fill=_hex(fg2), anchor="mm")
    y += 76
    if deal.coupon:
        d.text((60, y + 10), "Sepette", font=_font("Bold", 40), fill=WHITE)
        x = 60 + d.textlength("Sepette ", font=_font("Bold", 40)) + 6
        x = _badge(d, (x, y), deal.coupon, ACCENT, fg=BG_BOTTOM, size=40)
        d.text((x + 16, y + 10), "koduyla", font=_font("Bold", 40), fill=WHITE)
    else:
        d.text((60, y + 10), deal.campaign or "Sepette indirimli", font=_font("Bold", 40), fill=WHITE)
    y += 90
    d.text((60, y), tl(best.price), font=_font("ExtraBold", 100), fill=ACCENT)
    if orig > best.price:
        _badge(d, (W - 60 - 230, y + 18), f"-{tl(orig - best.price).replace(',00', '')}", RED, size=34)
    _cta(c, d, keyword, today, handle)
    return c
