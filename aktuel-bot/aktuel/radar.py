"""RADAR akışı: fiyatı gerçekten düşen pazaryeri ürünlerini bulur, hikâye olarak paylaşır,
her hikâyeye "RADAR yaz → linki DM'den al" otomasyonu bağlar (Zernio)."""
from __future__ import annotations

import html
import io
import logging
import time
from datetime import date, timedelta
from pathlib import Path
from urllib.parse import quote

from PIL import Image

from . import render, video
from .http import get_bytes
from .render_compare import tl
from .render_radar import marketplace_style, render_basket, render_radar_chart, render_story
from .sources import radar_akakce as src

log = logging.getLogger("aktuel")


def affiliate_url(url: str, marketplace: str, cfg) -> str:
    """config.AFFILIATE'e göre linki affiliate linke çevirir (tanımlı değilse aynen döner)."""
    aff = getattr(cfg, "AFFILIATE", {}) or {}
    mp = marketplace.lower()
    for key, rule in aff.items():
        if key.lower() not in mp:
            continue
        if rule.get("tag") and "amazon." in url:
            return url + ("&" if "?" in url else "?") + f"tag={rule['tag']}"
        if rule.get("template"):
            return rule["template"].format(url=url, url_enc=quote(url, safe=""))
    return url


def _img(url: str | None):
    if not url:
        return None
    try:
        return Image.open(io.BytesIO(get_bytes(url))).convert("RGBA")
    except Exception as e:
        log.warning("  ürün görseli indirilemedi: %s", e)
        return None


def find_deals(cfg, recent: set[str]) -> list:
    cands = src.list_candidates(cfg.RADAR_SCAN_PAGES, cfg.RADAR_MIN_DROP)
    n0 = len(cands)
    # Kitle market/ev alışverişi yapan 25-44 yaş: ev, mutfak, temizlik, bakım, bebek, evcil hayvan
    # önce; bilgisayar parçası, yazılım, oyun, hırdavat gibi niş kategoriler elenir.
    prio, block = getattr(cfg, "RADAR_CATEGORY_PRIORITY", []), getattr(cfg, "RADAR_CATEGORY_BLOCK", [])
    ranked = [(r, d) for d in cands if (r := src.category_rank(d.category, prio, block)) is not None]
    cands = [d for r, d in sorted(ranked, key=lambda x: (x[0], -x[1].drop_pct))]
    log.info("[Radar] %d aday (en az %%%d düşüş), kategori filtresinden sonra %d",
             n0, cfg.RADAR_MIN_DROP, len(cands))
    picked, inspected, used_brands = [], 0, set()
    for d in cands:
        if len(picked) >= cfg.RADAR_PER_RUN or inspected >= cfg.RADAR_MAX_INSPECT:
            break
        if d.id in recent or (d.brand and d.brand in used_brands):
            continue
        inspected += 1
        try:
            src.inspect(d, cfg.RADAR_MARKETPLACES)
        except Exception as e:
            log.warning("  %s incelenemedi: %s", d.name[:40], e)
            continue
        time.sleep(0.8)
        if not d.best:
            continue  # hedef pazaryerlerinde satılmıyor
        if not src.is_real_deal_by_history(d, d.best.price, cfg.RADAR_MIN_LOW_DAYS,
                                           cfg.RADAR_MIN_DROP_VS_TYPICAL):
            continue  # fiyat geçmişine göre gerçek fırsat değil (sahte indirim)
        if not src.resolve_link(d.best):
            continue
        d.best.url = affiliate_url(d.best.url, d.best.marketplace, cfg)
        picked.append(d)
        if d.brand:
            used_brands.add(d.brand)
        log.info("  🎯 %%%d %s [%s] | %s %s | %s", d.drop_pct, d.name[:50], d.category,
                 d.best.marketplace, d.best.price, d.best.url)
    log.info("[Radar] %d ürün incelendi, %d gerçek fırsat seçildi", inspected, len(picked))
    return picked


def find_basket_deals(cfg, recent: set[str], used_brands: set[str]) -> list:
    """Sepette indirimli / kuponlu ürünler; fiyat geçmişine göre gerçekten ucuz olanlar."""
    picked, inspected = [], 0
    for d in src.list_basket_candidates(cfg.SEPET_SCAN_PAGES):
        if len(picked) >= cfg.SEPET_PER_RUN or inspected >= cfg.SEPET_MAX_INSPECT:
            break
        if d.id in recent or (d.brand and d.brand in used_brands):
            continue
        inspected += 1
        try:
            src.inspect(d, [])
        except Exception as e:
            log.warning("  %s incelenemedi: %s", d.name[:40], e)
            continue
        time.sleep(0.8)
        typ = d.typical()
        if not d.best or not (d.coupon or d.campaign) or not d.original_price:
            continue
        if d.original_price <= d.best.price or (typ and d.best.price > typ * 1.02):
            continue  # "normal fiyat" şişirilmiş ya da geçmişe göre pahalı
        if not src.resolve_link(d.best):
            continue
        d.best.url = affiliate_url(d.best.url, d.best.marketplace, cfg)
        picked.append(d)
        if d.brand:
            used_brands.add(d.brand)
        log.info("  🛒 %s | %s → %s %s | kod %s | %s", d.name[:50], d.original_price, d.best.price,
                 d.best.marketplace, d.coupon, d.best.url)
    log.info("[Sepet] %d ürün incelendi, %d kart seçildi", inspected, len(picked))
    return picked


def post_reel(cfg, d, rdir: Path, handle: str, today: date, ig, host, z, reel_autos: list, tg=None):
    from . import reel_radar
    path = reel_radar.build(d, _img(d.image_url), rdir / "radar_reel.mp4", handle, cfg.RADAR_KEYWORD,
                            video.pick_track(cfg, today, 3))
    if not path:
        return
    cap = reel_radar.caption(d, cfg.RADAR_KEYWORD, getattr(cfg, "AD_DISCLOSURE", ""))
    post_id = ig.post_reel(host.upload(path, f"{rdir.name}_reel"), cap)
    log.info("  Radar Reels paylaşıldı: %s", d.name[:50])
    if z:
        media_id = z.wait_platform_post_id(post_id, timeout=300)
        if media_id:
            mp = marketplace_style(d.best.marketplace)[0]
            text = cfg.RADAR_DM_TEXT.format(name=d.name, price=tl(d.best.price), marketplace=mp)
            aid = z.create_story_dm(ig.account_id, media_id, f"Radar Reels {today} {d.name}",
                                    cfg.RADAR_DM_KEYWORDS, text, "Ürüne git", d.best.url,
                                    trigger="comment", comment_replies=cfg.RADAR_REEL_COMMENT_REPLIES)
            reel_autos.append({"id": aid, "date": today.isoformat(), "product": d.id})
            log.info("  Reels yorum→DM otomasyonu kuruldu")
        else:
            log.warning("  Reels medya kimliği alınamadı; yorum otomasyonu kurulamadı")
    if tg:
        tg.text(f"🎬 <b>Radar Reels paylaşıldı</b>: {html.escape(d.name)} – {html.escape(tl(d.best.price))}")


def run(cfg, state, today: date, out_dir: Path, handle: str, ig=None, host=None, tg=None) -> int:
    rs = state.data.setdefault("radar", {})
    autos = state.data.setdefault("radar_automations", [])

    # Dünkü hikâyelerin süresi doldu: DM otomasyonlarını temizle.
    z = getattr(ig, "z", None)
    if z and autos:
        keep = []
        for a in autos:
            if a["date"] < (today - timedelta(days=1)).isoformat():
                try:
                    z.delete_automation(a["id"])
                except Exception as e:
                    log.warning("  eski otomasyon silinemedi (%s): %s", a["id"], e)
            else:
                keep.append(a)
        autos[:] = keep

    reel_autos = state.data.setdefault("radar_reel_automations", [])
    if z and reel_autos:
        keep = []
        for a in reel_autos:
            if a["date"] < (today - timedelta(days=cfg.RADAR_REEL_KEEP_DAYS)).isoformat():
                try:
                    z.delete_automation(a["id"])
                except Exception as e:
                    log.warning("  eski Reels otomasyonu silinemedi (%s): %s", a["id"], e)
            else:
                keep.append(a)
        reel_autos[:] = keep

    cutoff = (today - timedelta(days=cfg.RADAR_NO_REPEAT_DAYS)).isoformat()
    recent = {pid for pid, d in rs.items() if d >= cutoff}
    deals = find_deals(cfg, recent)
    try:
        deals += find_basket_deals(cfg, recent, {d.brand for d in deals if d.brand})
    except Exception as e:
        log.error("[Sepet] HATA: %s", e)
    if not deals:
        log.info("[Radar] bugün yeni gerçek fırsat yok.")
        return True
    if ig and hasattr(ig, "quota_left"):
        left = ig.quota_left()
        if left is not None and left < len(deals):
            if left <= 0:
                log.warning("[Radar] Instagram 24 saatlik kotası dolu; sonraki turda denenecek.")
                return False
            deals = deals[:left]
            log.info("[Radar] kota nedeniyle %d ürünle sınırlandı", left)

    rdir = out_dir / f"radar_{today.isoformat()}_{len(rs)}"
    stories = []
    for i, d in enumerate(deals, 1):
        img = _img(d.image_url)
        if d.kind == "sepet":
            im = render_basket(d, img, i, len(deals), today, handle, cfg.RADAR_KEYWORD)
        elif d.history and d.typical():
            im = render_radar_chart(d, img, i, len(deals), today, handle, cfg.RADAR_KEYWORD)
        else:
            im = render_story(d, img, i, len(deals), today, handle, cfg.RADAR_KEYWORD)
        stories.append(render.save_jpeg(im.convert("RGB"), rdir / f"story_{i:02d}.jpg"))
    log.info("  hazır: %s (%d hikâye)", rdir, len(stories))

    live = bool(ig or tg)
    posted = 0
    media = video.story_videos(stories, cfg, today, offset=2) if ig else stories
    lines = []
    for i, (d, p) in enumerate(zip(deals, media), 1):
        code = f" · kod {d.coupon}" if d.coupon else ""
        lines.append(f"{i}. {d.name} – {tl(d.best.price)} ({d.best.marketplace}{code})\n{d.best.url}")
        if not ig:
            continue
        try:
            post_id = ig.post_story(host.upload(p, f"{rdir.name}_{p.stem}"))
            if z:
                media_id = z.wait_platform_post_id(post_id)
                if media_id:
                    mp = marketplace_style(d.best.marketplace)[0]
                    if d.kind == "sepet":
                        code = f"\n🏷️ Sepette kod: {d.coupon}" if d.coupon else ""
                        text = cfg.SEPET_DM_TEXT.format(name=d.name, price=tl(d.best.price), marketplace=mp, code=code)
                    else:
                        text = cfg.RADAR_DM_TEXT.format(name=d.name, price=tl(d.best.price), marketplace=mp)
                    aid = z.create_story_dm(ig.account_id, media_id, f"Radar {today} #{i} {d.name}",
                                            cfg.RADAR_DM_KEYWORDS, text, "Ürüne git", d.best.url)
                    autos.append({"id": aid, "date": today.isoformat(), "product": d.id})
                    log.info("  hikâye #%d paylaşıldı, DM otomasyonu kuruldu", i)
                else:
                    log.warning("  hikâye #%d paylaşıldı ama medya kimliği alınamadı (DM kurulamadı)", i)
        except Exception as e:
            log.error("  hikâye #%d HATA: %s", i, e)
            continue
        rs[d.id] = today.isoformat()
        posted += 1

    # Günün Fırsatı Reels'i: en iyi radar fırsatı (fiyat geçmişi olan) için
    if ig and getattr(cfg, "RADAR_REEL", False) and hasattr(ig, "post_reel"):
        top = next((d for d in deals if d.kind == "radar" and d.history and d.typical() and d.id in rs), None)
        left = ig.quota_left() if hasattr(ig, "quota_left") else None
        if top and (left is None or left >= 1):
            try:
                post_reel(cfg, top, rdir, handle, today, ig, host, z, reel_autos, tg)
            except Exception as e:
                log.error("  Radar Reels HATA: %s", e)

    if tg:
        body = "\n\n".join(html.escape(x) for x in lines)
        if ig:
            tg.text(f"🎯 <b>Radar paylaşıldı</b> ({len(deals)} ürün)\n\n{body}")
        else:
            tg.text(f"🎯 <b>RADAR</b> – {len(deals)} gerçek fırsat. Hikâyeleri paylaş, "
                    f"link çıkartmasına aşağıdaki linkleri ekle:\n\n{body}")
            tg.photos(stories)
            for d in deals:
                rs[d.id] = today.isoformat()
    if not live:
        log.info("\n".join(lines))
    # eski kayıtları temizle
    for pid in [k for k, v in rs.items() if v < (today - timedelta(days=60)).isoformat()]:
        del rs[pid]
    return posted > 0 or not ig
