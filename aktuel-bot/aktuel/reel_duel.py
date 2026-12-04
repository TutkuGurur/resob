"""Fiyat Düellosu Reels'i: tek ürün, marketler yarışıyor (~8 sn, 30 fps, gerçek animasyon).

Akış: "X TL FARK!" girişi → ürün kartı → market fiyat çubukları pahalıdan ucuza sayarak
uzar → en ucuz yeşil yanar, "EN UCUZ" damgası → "Sen nereden alıyorsun? Yoruma yaz".
Kısa ve döngüye uygun: Instagram'da tekrar izlenme ve yorum sinyali için tasarlandı.
"""
from __future__ import annotations

import logging
import math
import shutil
import subprocess
from datetime import date
from pathlib import Path

from PIL import Image, ImageDraw

from .render import STORY_SIZE, _font, _hex
from .render_compare import (ACCENT, BAD, GOOD, MARKET_STYLE, MUTED, WHITE, _gradient,
                             _product_card, _wrap, date_tr, market_name, tl)
from .reel import _ffmpeg
from .video import audio_filter

log = logging.getLogger("aktuel")
W, H = STORY_SIZE
FPS = 30
BAR = (78, 62, 140)


def _ease(x: float) -> float:
    x = max(0.0, min(1.0, x))
    return 1 - (1 - x) ** 3


def _pop(x: float) -> float:
    """0→1 arası, sonunda hafif taşma (zıplama)."""
    x = max(0.0, min(1.0, x))
    return 1 + 2.2 * (x - 1) ** 3 + 1.2 * (x - 1) ** 2 if x < 1 else 1.0


def _money(v: float) -> str:
    return tl(v).replace(" TL", "")


def pick(products):
    """Düelloya en çarpıcı ürün: TL farkı en büyük olan (en az 3 market)."""
    pool = [p for p in products if len(p.offers) >= 3]
    return max(pool, key=lambda p: (p.diff, p.spread)) if pool else None


class _Scene:
    def __init__(self, product, img, today: date, area: str, handle: str):
        self.p, self.handle = product, handle
        self.offers = sorted(product.offers.values(), key=lambda o: -o.price)[:7]  # pahalıdan ucuza
        self.n = len(self.offers)
        self.lo = min(o.price for o in self.offers)
        self.hi = max(o.price for o in self.offers)
        self.row_start = [1.3 + k * 0.42 for k in range(self.n)]
        self.rows_end = self.row_start[-1] + 0.6
        self.stamp_t = self.rows_end + 0.15
        self.cta_t = self.stamp_t + 0.7
        self.total = max(8.0, self.cta_t + 3.0)
        # sabit arka plan: degrade + üst etiket + ürün kartı + ad
        base = _gradient(STORY_SIZE)  # RGB üstüne yarı saydam çizim düzgün karışır
        d = ImageDraw.Draw(base, "RGBA")
        f = _font("ExtraBold", 34)
        label = "AYNI ÜRÜN, FARKLI FİYAT"
        tw = d.textlength(label, font=f)
        d.rounded_rectangle(((W - tw) / 2 - 30, 90, (W + tw) / 2 + 30, 150), 30, fill=(255, 255, 255, 40))
        d.text((W / 2, 120), label, font=f, fill=WHITE, anchor="mm")
        d.text((W / 2, 180), f"{date_tr(today)} · {area}", font=_font("SemiBold", 28), fill=MUTED, anchor="mm")
        self.base = base.convert("RGBA")
        card = Image.new("RGBA", (W, 620), (0, 0, 0, 0))
        _product_card(card, img, (190, 10, W - 190, 480))
        cd = ImageDraw.Draw(card)
        y = 505
        for line in _wrap(cd, product.title, _font("Bold", 44), W - 120, 2):
            cd.text((W / 2, y), line, font=_font("Bold", 44), fill=WHITE, anchor="ma")
            y += 52
        self.card = card
        self.rows_top = 1110 if self.n <= 4 else 1090
        self.row_h = min(135, int(600 / max(self.n, 1)))

    def _bar_w(self, price: float) -> int:
        floor = self.lo * 0.75
        return int(150 + (price - floor) / max(self.hi - floor, 0.01) * 330)

    def frame(self, t: float) -> Image.Image:
        c = self.base.copy()
        d = ImageDraw.Draw(c, "RGBA")
        # giriş: "X TL FARK!" zıplayarak gelir
        s = _pop(t / 0.5)
        if s > 0.02:
            txt = f"{self.p.diff:,.0f} TL FARK!".replace(",", ".")
            f = _font("ExtraBold", max(10, int(118 * s)))
            d.text((W / 2, 300), txt, font=f, fill=ACCENT, anchor="mm",
                   stroke_width=max(1, int(6 * s)), stroke_fill=(30, 10, 70))
            if t > 0.4:
                a = _ease((t - 0.4) / 0.3)
                d.text((W / 2, 400), "Hangi markette daha ucuz?", font=_font("Bold", 46),
                       fill=(255, 255, 255, int(255 * a)), anchor="mm")
        # ürün kartı aşağıdan kayar
        a = _ease((t - 0.45) / 0.5)
        if a > 0:
            card = self.card if a >= 1 else self.card.copy()
            if a < 1:
                card.putalpha(card.split()[3].point(lambda v: int(v * a)))
            c.alpha_composite(card, (0, 460 + int(80 * (1 - a))))
            d = ImageDraw.Draw(c, "RGBA")
        # market çubukları
        big = self.row_h >= 110
        fchip, fprice = _font("ExtraBold", 40 if big else 34), _font("ExtraBold", 54 if big else 44)
        for k, o in enumerate(self.offers):
            p = _ease((t - self.row_start[k]) / 0.6)
            if p <= 0:
                continue
            y = self.rows_top + k * self.row_h
            h = self.row_h - 22
            name, bg, fg = MARKET_STYLE.get(o.market, (market_name(o.market), "#64748B", "#FFFFFF"))
            x0 = 60 - int(40 * (1 - p))
            d.rounded_rectangle((x0, y, x0 + 230, y + h), h // 2, fill=_hex(bg) + (int(255 * min(1, p * 2)),))
            d.text((x0 + 115, y + h / 2), name, font=fchip if len(name) < 10 else _font("ExtraBold", 28),
                   fill=_hex(fg), anchor="mm")
            cheapest, priciest = o.price == self.lo, o.price == self.hi
            col = BAR
            if t >= self.stamp_t:
                col = GOOD if cheapest else (BAD if priciest else BAR)
            bx = 305
            bw = int(self._bar_w(o.price) * p)
            d.rounded_rectangle((bx, y + 6, bx + max(bw, h - 12), y + h - 6), (h - 12) // 2, fill=col)
            val = _money(o.price * p)
            d.text((bx + max(bw, h) + 18, y + h / 2), val, font=fprice, fill=WHITE, anchor="lm")
            if cheapest and t >= self.stamp_t:
                z = _pop((t - self.stamp_t) / 0.35)
                fs = _font("ExtraBold", max(8, int(32 * z)))
                lbl = "EN UCUZ"
                lw = d.textlength(lbl, font=fs)
                sx = bx + max(bw, h) + 18 + d.textlength(val, font=fprice) + 24
                sx = min(sx, W - lw - 50)
                d.rounded_rectangle((sx, y + h / 2 - 26 * z, sx + lw + 32, y + h / 2 + 26 * z), 14, fill=ACCENT)
                d.text((sx + 16 + lw / 2, y + h / 2), lbl, font=fs, fill=(30, 10, 70), anchor="mm")
        # en ucuz anında hafif parlama
        if self.stamp_t <= t < self.stamp_t + 0.25:
            fl = 1 - (t - self.stamp_t) / 0.25
            c.alpha_composite(Image.new("RGBA", (W, H), (255, 255, 255, int(70 * fl))))
            d = ImageDraw.Draw(c, "RGBA")
        # kapanış çağrısı
        a = _ease((t - self.cta_t) / 0.4)
        if a > 0:
            y = self.rows_top + self.n * self.row_h + 40
            y = max(y, 1650)
            pulse = 1 + 0.025 * math.sin((t - self.cta_t) * 7)
            bw, bh = int(900 * pulse), int(120 * pulse)
            box = Image.new("RGBA", (bw, bh), (0, 0, 0, 0))
            bd = ImageDraw.Draw(box)
            bd.rounded_rectangle((0, 0, bw - 1, bh - 1), bh // 2, fill=ACCENT)
            bd.text((bw / 2, bh / 2), "Sen nereden alıyorsun? Yoruma yaz!", font=_font("ExtraBold", int(44 * pulse)),
                    fill=(30, 10, 70), anchor="mm")
            if a < 1:
                box.putalpha(box.split()[3].point(lambda v: int(v * a)))
            c.alpha_composite(box, ((W - bw) // 2, y - (bh - 120) // 2))
            d = ImageDraw.Draw(c, "RGBA")
            if self.handle:
                d.text((W / 2, y + 170), f"@{self.handle} · Kaynak: marketfiyati.org.tr",
                       font=_font("SemiBold", 28), fill=MUTED + (int(255 * a),), anchor="mm")
        return c


def build(product, img, today: date, area: str, handle: str, out: Path, music: Path | None = None) -> Path | None:
    ffmpeg = _ffmpeg()
    if not ffmpeg:
        log.warning("  ffmpeg yok, Düello Reels'i üretilemedi.")
        return None
    sc = _Scene(product, img, today, area, handle)
    fdir = out.parent / (out.stem + "_frames")
    shutil.rmtree(fdir, ignore_errors=True)
    fdir.mkdir(parents=True, exist_ok=True)
    nfr = int(sc.total * FPS)
    for i in range(nfr):
        sc.frame(i / FPS).convert("RGB").save(fdir / f"{i:04d}.jpg", quality=90)
    cmd = [ffmpeg, "-y", "-loglevel", "error", "-framerate", str(FPS), "-i", str(fdir / "%04d.jpg")]
    if music and music.exists():
        cmd += ["-stream_loop", "-1", "-i", str(music), "-af", audio_filter(sc.total)]
    else:
        cmd += ["-f", "lavfi", "-i", "anullsrc=r=44100:cl=stereo"]
    cmd += ["-t", f"{sc.total:.2f}", "-c:v", "libx264", "-pix_fmt", "yuv420p", "-preset", "veryfast",
            "-crf", "20", "-c:a", "aac", "-b:a", "128k", "-shortest", "-movflags", "+faststart", str(out)]
    subprocess.run(cmd, check=True)
    shutil.rmtree(fdir, ignore_errors=True)
    log.info("  Düello Reels'i hazır: %s (%.1f sn)", out, sc.total)
    return out


def caption(product, area: str, ad: str = "") -> str:
    offers = product.sorted_offers
    lo, hi = offers[0], offers[-1]
    lines = [f"🥊 {product.title}",
             f"✅ {market_name(lo.market)}: {tl(lo.price)}",
             f"❌ {market_name(hi.market)}: {tl(hi.price)}",
             f"😱 Aynı ürün, tam {tl(product.diff)} fark!", "",
             "💬 Sen bunu nereden alıyorsun? Yoruma yaz!",
             "📩 Evin alışverişini yapana gönder, boşuna fazla ödemesin.",
             "🔔 Her gün yeni fiyat düellosu için takip et.", "",
             f"ℹ️ Fiyatlar marketfiyati.org.tr'den ({area}); mağazaya göre değişebilir.", ""]
    if ad:
        lines.append(ad)
    tags = ["marketfiyatları", "fiyatkarşılaştırma", "aynıürünfarklıfiyat", "bim", "a101", "şok",
            "migros", "carrefoursa", "indirim", "tasarruf", "ucuzluk", "alışveriş", "aktüel"]
    lines.append(" ".join("#" + t for t in tags))
    return "\n".join(lines)[:2200]
