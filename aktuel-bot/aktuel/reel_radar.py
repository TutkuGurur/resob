"""Günün Fırsatı Reels'i: radarın en iyi fırsatı için ~12 sn'lik müzikli dikey video.

Akış: dikkat çeken giriş (N günün en düşük fiyatı!) → fiyat grafiği çiziliyor, bugün kırmızı
noktaya düşüyor → "Genelde X → Bugün Y" → "Linki almak için yorumlara RADAR yaz".
"""
from __future__ import annotations

import logging
import shutil
import subprocess
from pathlib import Path

from PIL import Image, ImageDraw, ImageOps

from .render import STORY_SIZE, _font, _hex
from .render_compare import _wrap, tl
from .render_radar import (ACCENT, BG_BOTTOM, GREEN, MUTED, RED, TEAL, WHITE, _badge, _bg,
                           _product_card, _radar_icon, draw_chart, marketplace_style)
from .reel import _ffmpeg
from .video import audio_filter

log = logging.getLogger("aktuel")
W, H = STORY_SIZE


def hook_text(deal) -> str:
    exact = deal.lowest_days(deal.best.price)
    near = deal.lowest_days(deal.best.price, 0.03)
    if exact >= 30:
        return f"{exact} günün en düşük fiyatı!"
    if near >= 30:
        return f"{near} günün en ucuz seviyesi!"
    typ = deal.typical()
    if typ:
        return f"Genelde %{round((1 - deal.best.price / typ) * 100)} daha pahalı!"
    return "Radara takıldı!"


def _top(d):
    _radar_icon(d, 112, 250, 44)
    d.text((180, 223), "RADAR", font=_font("ExtraBold", 60), fill=WHITE, anchor="lm")
    d.text((182, 281), "Günün fırsatı", font=_font("SemiBold", 30), fill=MUTED, anchor="lm")


def _frame(deal, img, stage: str, t: float = 1.0, keyword: str = "RADAR", handle: str = ""):
    c = _bg(STORY_SIZE)
    d = ImageDraw.Draw(c)
    _top(d)
    best = deal.best
    typ = deal.typical()
    if stage == "hook":
        _product_card(c, img, (60, 340, W - 60, 1000))
        f = _font("ExtraBold", 76)
        y = 1060
        for line in _wrap(d, hook_text(deal), f, W - 120, 2):
            d.text((W / 2, y), line, font=f, fill=ACCENT, anchor="ma")
            y += 92
        for line in _wrap(d, deal.name, _font("Bold", 42), W - 120, 2):
            d.text((W / 2, y + 20), line, font=_font("Bold", 42), fill=WHITE, anchor="ma")
            y += 52
        return c
    # grafik / fiyat / kapanış sahneleri ortak üst kısım
    _product_card(c, img, (60, 340, W - 60, 700))
    draw_chart(c, (60, 730, W - 60, 1110), deal.history, upto=t if stage == "chart" else None)
    y = 1140
    for line in _wrap(d, deal.name, _font("ExtraBold", 42), W - 120, 2):
        d.text((60, y), line, font=_font("ExtraBold", 42), fill=WHITE)
        y += 52
    if stage in ("price", "cta"):
        y += 10
        if typ and typ > best.price:
            g = f"Genelde {tl(typ)}"
            fg = _font("SemiBold", 40)
            d.text((60, y), g, font=fg, fill=MUTED)
            d.line((60 + d.textlength("Genelde ", font=fg), y + 26, 60 + d.textlength(g, font=fg), y + 26),
                   fill=RED, width=5)
        name, bg, fg2 = marketplace_style(best.marketplace)
        f_mp = _font("Bold", 36)
        mw = d.textlength(name, font=f_mp) + 50
        d.rounded_rectangle((W - 60 - mw, y - 4, W - 60, y + 60), 20, fill=_hex(bg))
        d.text((W - 60 - mw / 2, y + 28), name, font=f_mp, fill=_hex(fg2), anchor="mm")
        y += 70
        d.text((60, y), f"Bugün {tl(best.price)}", font=_font("ExtraBold", 84), fill=ACCENT)
        if typ and typ > best.price:
            _badge(d, (60, y + 110), f"-%{round((1 - best.price / typ) * 100)}", RED, size=38)
            d.text((60 + 170, y + 124), hook_text(deal).rstrip("!"), font=_font("Bold", 36), fill=GREEN)
    if stage == "cta":
        top = H - 430
        d.rounded_rectangle((60, top, W - 60, top + 230), 40, fill=TEAL)
        d.text((W / 2, top + 62), "Linki almak için", font=_font("Bold", 44), fill=BG_BOTTOM, anchor="mm")
        d.text((W / 2, top + 135), f"yorumlara  {keyword}  yaz", font=_font("ExtraBold", 62), fill=BG_BOTTOM, anchor="mm")
        d.text((W / 2, top + 198), "DM'den hemen gönderelim", font=_font("SemiBold", 32), fill=BG_BOTTOM, anchor="mm")
        if handle:
            d.text((W / 2, top + 270), f"@{handle} · Kaynak: akakce.com", font=_font("SemiBold", 26), fill=MUTED, anchor="mm")
    return c


def build(deal, img, out: Path, handle: str, keyword: str = "RADAR", music: Path | None = None) -> Path | None:
    ffmpeg = _ffmpeg()
    if not ffmpeg or not deal.history or not deal.best:
        return None
    fdir = out.parent / (out.stem + "_frames")
    fdir.mkdir(parents=True, exist_ok=True)
    frames: list[tuple[Path, float]] = []

    def add(im, sec):
        p = fdir / f"f{len(frames):03d}.jpg"
        im.convert("RGB").save(p, "JPEG", quality=90)
        frames.append((p, sec))

    add(_frame(deal, img, "hook", keyword=keyword, handle=handle), 2.2)
    steps = 24
    for k in range(1, steps + 1):
        add(_frame(deal, img, "chart", k / steps, keyword, handle), 3.0 / steps)
    add(_frame(deal, img, "chart", 1.0, keyword, handle), 0.8)
    add(_frame(deal, img, "price", keyword=keyword, handle=handle), 2.8)
    add(_frame(deal, img, "cta", keyword=keyword, handle=handle), 3.5)

    lst = fdir / "list.txt"
    lines = []
    for p, sec in frames:
        lines += [f"file '{p.name}'", f"duration {sec:.3f}"]
    lines.append(f"file '{frames[-1][0].name}'")
    lst.write_text("\n".join(lines) + "\n", encoding="utf-8")
    total = sum(sec for _, sec in frames)
    cmd = [ffmpeg, "-y", "-loglevel", "error", "-f", "concat", "-safe", "0", "-i", str(lst)]
    if music and music.exists():
        cmd += ["-stream_loop", "-1", "-i", str(music), "-af", audio_filter(total)]
    else:
        cmd += ["-f", "lavfi", "-i", "anullsrc=r=44100:cl=stereo"]
    cmd += ["-t", f"{total:.2f}", "-vf", "fps=30,format=yuv420p", "-c:v", "libx264", "-preset", "veryfast",
            "-crf", "21", "-c:a", "aac", "-b:a", "128k", "-shortest", "-movflags", "+faststart", str(out)]
    subprocess.run(cmd, check=True)
    shutil.rmtree(fdir, ignore_errors=True)
    log.info("  Radar Reels hazır: %s (%.0f sn)", out, total)
    return out


def caption(deal, keyword: str, ad: str = "") -> str:
    best, typ = deal.best, deal.typical()
    lines = [f"🎯 {hook_text(deal)}", "", f"🛒 {deal.name}"]
    if typ and typ > best.price:
        lines.append(f"💸 Genelde {tl(typ)} → Bugün {tl(best.price)} ({marketplace_style(best.marketplace)[0]})")
    else:
        lines.append(f"💸 Bugün {tl(best.price)} ({marketplace_style(best.marketplace)[0]})")
    lines += ["", f"👇 Linki almak için yorumlara {keyword} yaz, DM'den gönderelim!",
              "🔔 Her gün fiyatı gerçekten düşen ürünler için takip et.",
              "ℹ️ Fiyatlar anlık değişebilir. Fiyat geçmişi: akakce.com"]
    if ad:
        lines.append(ad)
    lines += ["", "#indirim #fırsat #fiyatdüştü #radar #alışveriş #kampanya #ucuzluk #tasarruf"]
    return "\n".join(lines)
