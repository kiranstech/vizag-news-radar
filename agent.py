#!/usr/bin/env python3
"""Autonomous Vizag 30-Min News & Media AI Agent.

Features (zero mandatory third-party packages — pure Python 3.12 stdlib):
- Fetches live Vizag/Visakhapatnam news from verified English & Telugu RSS feeds,
  YouTube video feeds, and publicly indexed Instagram/X posts.
- Extracts source photos (`media:content`, `enclosure`, `<img>`, and optional `og:image`).
- Optional official Meta Instagram Graph API integration (`IG_ACCESS_TOKEN`, `IG_USER_ID`).
- Optional Gemini AI enrichment (`GEMINI_API_KEY`) for Telugu->English summaries,
  virality scores, and sharper Instagram Reel/Carousel hooks.
- Deduplicates across cycles using `data/seen.json` and stores rolling `data/updates.json`.
- Optional Telegram Bot push notifications (`TELEGRAM_BOT_TOKEN`, `TELEGRAM_CHAT_ID`).
- Builds a mobile-first self-contained dashboard at `docs/index.html`.
"""

from __future__ import annotations

import hashlib
import html
import json
import os
import re
import ssl
import urllib.error
import urllib.parse
import urllib.request
import xml.etree.ElementTree as ET
from datetime import datetime, timedelta, timezone
from email.utils import parsedate_to_datetime
from pathlib import Path
from typing import Any

import config
from render_dashboard import render_html

BASE_DIR = Path(__file__).resolve().parent
DATA_DIR = BASE_DIR / "data"
SEEN_PATH = DATA_DIR / "seen.json"
UPDATES_PATH = DATA_DIR / "updates.json"
DASHBOARD_PATH = BASE_DIR / "docs" / "index.html"

UA = "Mozilla/5.0 (compatible; VizagNewsRadar/1.0; +https://github.com)"
SSL_CTX = ssl.create_default_context()

MRSS_CONTENT = "{http://search.yahoo.com/mrss/}content"
MRSS_THUMB = "{http://search.yahoo.com/mrss/}thumbnail"
CONTENT_ENCODED = "{http://purl.org/rss/1.0/modules/content/}encoded"


def _clean_text(raw: str | None, max_len: int = 280) -> str:
    if not raw:
        return ""
    txt = html.unescape(raw)
    txt = re.sub(r"<[^>]+>", " ", txt)
    txt = re.sub(r"\s+", " ", txt).strip()
    if len(txt) > max_len:
        txt = txt[: max_len - 1].rstrip() + "…"
    return txt


def _normalize_title_key(title: str) -> str:
    # Strip trailing source suffixes like " - The Hindu"
    t = re.sub(r"\s[-|–—]\s[^-|–—]{2,35}$", "", title).lower()
    t = re.sub(r"[^a-z0-9\u0c00-\u0c7f]+", " ", t).strip()
    return " ".join(t.split()[:10])


def _is_telugu(text: str) -> bool:
    return bool(re.search(r"[\u0c00-\u0c7f]", text))


def _has_keyword(text: str, keywords: tuple[str, ...]) -> bool:
    low = text.lower()
    for kw in keywords:
        if kw.isascii():
            if re.search(rf"(?<![a-z0-9]){re.escape(kw)}(?![a-z0-9])", low):
                return True
        else:
            if kw in low:
                return True
    return False


def _is_vizag_relevant(text: str) -> bool:
    return _has_keyword(text, config.VIZAG_KEYWORDS)


def _parse_date(raw: str | None) -> datetime:
    if not raw:
        return datetime.now(timezone.utc)
    try:
        dt = parsedate_to_datetime(raw)
        if dt.tzinfo is None:
            dt = dt.replace(tzinfo=timezone.utc)
        return dt.astimezone(timezone.utc)
    except Exception:
        pass
    try:
        return datetime.fromisoformat(raw.replace("Z", "+00:00")).astimezone(timezone.utc)
    except Exception:
        return datetime.now(timezone.utc)


def _http_get(url: str, timeout: int = 12, max_bytes: int = 2_000_000) -> bytes:
    req = urllib.request.Request(url, headers={"User-Agent": UA})
    with urllib.request.urlopen(req, timeout=timeout, context=SSL_CTX) as resp:
        return resp.read(max_bytes)


def _extract_img_from_item(item: ET.Element) -> str:
    mc = item.find(MRSS_CONTENT)
    if mc is not None and mc.attrib.get("url"):
        return mc.attrib["url"].strip()
    mt = item.find(MRSS_THUMB)
    if mt is not None and mt.attrib.get("url"):
        return mt.attrib["url"].strip()
    enc = item.find("enclosure")
    if enc is not None and enc.attrib.get("url"):
        typ = enc.attrib.get("type", "")
        if "image" in typ or re.search(r"\.(jpe?g|png|webp)(\?|$)", enc.attrib["url"], re.I):
            return enc.attrib["url"].strip()
    for tag in ("description", CONTENT_ENCODED):
        raw = item.findtext(tag) or ""
        m = re.search(r'<img[^>]+src=["\']([^"\']+)["\']', raw, re.I)
        if m and m.group(1).startswith(("https://", "http://")):
            return html.unescape(m.group(1))
    return ""


def _youtube_thumb(url: str) -> str:
    m = re.search(r"(?:youtube\.com/watch\?v=|youtu\.be/|youtube\.com/shorts/)([A-Za-z0-9_-]{11})", url)
    if m:
        return f"https://i.ytimg.com/vi/{m.group(1)}/hqdefault.jpg"
    return ""


def _fetch_og_image(url: str) -> str:
    """Best-effort og:image fetch for direct publisher URLs (never Google News wrappers)."""
    if not url or "news.google.com" in url:
        return ""
    try:
        chunk = _http_get(url, timeout=6, max_bytes=120_000).decode("utf-8", errors="ignore")
    except Exception:
        return ""
    patterns = (
        r'<meta[^>]+property=["\']og:image["\'][^>]+content=["\']([^"\']+)["\']',
        r'<meta[^>]+content=["\']([^"\']+)["\'][^>]+property=["\']og:image["\']',
        r'<meta[^>]+name=["\']twitter:image["\'][^>]+content=["\']([^"\']+)["\']',
    )
    for pat in patterns:
        m = re.search(pat, chunk, re.I)
        if m:
            img = html.unescape(m.group(1).strip())
            if img.startswith(("https://", "http://")) and "logo" not in img.lower():
                return img
    return ""


def _classify(title: str, summary: str) -> str:
    blob = f"{title} {summary}"
    for category, words in config.CATEGORY_RULES:
        if _has_keyword(blob, words):
            return category
    return "General"


def _score_item(item: dict[str, Any]) -> tuple[int, bool]:
    blob = f"{item['title']} {item['summary']}"
    score = 5
    is_breaking = _has_keyword(blob, config.BREAKING_KEYWORDS)
    if is_breaking:
        score += 3
    if item.get("source_type") == "video":
        score += 1
    if item.get("image_url"):
        score += 1
    if item.get("category") in ("Weather", "Crime/Safety", "Events/Culture", "Traffic/Civic"):
        score += 1
    # Boost very fresh items (< 3 hours old)
    try:
        age_h = (datetime.now(timezone.utc) - datetime.fromisoformat(item["published_at"])).total_seconds() / 3600
        if age_h <= 2:
            score += 1
    except Exception:
        pass
    return min(10, score), is_breaking


def _build_default_caption(item: dict[str, Any]) -> tuple[str, str]:
    title = item["title"]
    cat = item.get("category", "Update")
    src = item.get("source", "Source")
    kind = item.get("source_type", "news")
    if kind == "video":
        hook = f"VIZAG VIDEO UPDATE: {title[:90]}"
        cta = "Check the source clip & credit the reporter before reposting."
    elif kind == "instagram":
        hook = f"TRENDING IN VIZAG: {title[:90]}"
        cta = "Review original IG post & collaborate/credit the creator."
    else:
        hook = f"VIZAG {cat.upper()}: {title[:90]}"
        cta = "Save & share with someone in Vizag who needs to know!"
    tags = "#Vizag #Visakhapatnam #VizagNews #VizagUpdates #AndhraPradesh #CityOfDestiny"
    caption = f"{hook}\n\n{item.get('summary') or title}\n\n{cta}\nSource: {src}\n\n{tags}"
    return hook, caption


def fetch_rss_feed(feed: dict[str, Any]) -> tuple[list[dict[str, Any]], dict[str, Any]]:
    name = feed["name"]
    results: list[dict[str, Any]] = []
    try:
        raw = _http_get(feed["url"], timeout=12)
        root = ET.fromstring(raw)
        xml_items = root.findall(".//item")
        cutoff = datetime.now(timezone.utc) - timedelta(hours=config.MAX_AGE_HOURS)
        for el in xml_items:
            raw_title = el.findtext("title") or ""
            title = _clean_text(raw_title, 200)
            if not title:
                continue
            link = (el.findtext("link") or "").strip()
            raw_desc = el.findtext("description") or ""
            summary = _clean_text(raw_desc, 260)
            # Clean redundant Google News anchor descriptions that repeat the title
            if "news.google.com" in feed["url"] and summary.startswith(title[:28]):
                summary = ""

            src_el = el.find("source")
            source_name = (src_el.text.strip() if src_el is not None and src_el.text else name)
            # Remove duplicate " - Source" suffix on Google News titles
            if src_el is not None and src_el.text and title.endswith(f" - {src_el.text.strip()}"):
                title = title[: -(len(src_el.text.strip()) + 3)].strip()
            title = re.sub(r"\s*[-–—]\s*Yo!?\s*Vizag\s*$", "", title, flags=re.I).strip()

            if feed.get("drop_short_titles") and (len(title) < 28 or len(title.split()) < 4):
                continue

            if feed.get("filter_vizag") and not _is_vizag_relevant(f"{title} {summary}"):
                continue

            pub_dt = _parse_date(el.findtext("pubDate"))
            if pub_dt < cutoff:
                continue

            img = _extract_img_from_item(el) or _youtube_thumb(link)
            lang = "te" if _is_telugu(title) else feed.get("lang", "en")
            category = _classify(title, summary)
            item_id = hashlib.sha256(f"{_normalize_title_key(title)}|{link[:80]}".encode("utf-8")).hexdigest()[:16]

            rec: dict[str, Any] = {
                "id": item_id,
                "title": title,
                "summary": summary,
                "source": source_name,
                "source_type": feed["source_type"],
                "lang": lang,
                "category": category,
                "url": link,
                "image_url": img,
                "media_label": "Video" if feed["source_type"] == "video" else ("IG Post" if feed["source_type"] == "instagram" else "Article"),
                "published_at": pub_dt.isoformat(),
                "is_new": False,
            }
            score, is_breaking = _score_item(rec)
            rec["score"] = score
            rec["is_breaking"] = is_breaking
            hook, cap = _build_default_caption(rec)
            rec["ig_hook"] = hook
            rec["ig_caption"] = cap
            results.append(rec)
            if len(results) >= int(feed.get("limit", 15)):
                break
        return results, {"name": name, "ok": True, "count": len(results)}
    except Exception as exc:
        return [], {"name": name, "ok": False, "count": 0, "error": str(exc)[:100]}


def fetch_instagram_graph_api() -> tuple[list[dict[str, Any]], dict[str, Any] | None]:
    """Optional official Meta Instagram Graph API hashtag fetch (zero scraping)."""
    token = os.getenv("IG_ACCESS_TOKEN", "").strip()
    ig_user_id = os.getenv("IG_USER_ID", "").strip()
    hashtags_raw = os.getenv("IG_HASHTAGS", "vizag,visakhapatnam,vizagnews").strip()
    if not token or not ig_user_id:
        return [], None

    results: list[dict[str, Any]] = []
    tags = [t.strip().lstrip("#") for t in hashtags_raw.split(",") if t.strip()][:3]
    try:
        for tag in tags:
            q_url = (
                "https://graph.facebook.com/v21.0/ig_hashtag_search?"
                + urllib.parse.urlencode({"user_id": ig_user_id, "q": tag, "access_token": token})
            )
            data = json.loads(_http_get(q_url, timeout=10).decode("utf-8"))
            ids = data.get("data", [])
            if not ids:
                continue
            tag_id = ids[0]["id"]
            media_url = (
                f"https://graph.facebook.com/v21.0/{tag_id}/recent_media?"
                + urllib.parse.urlencode({
                    "user_id": ig_user_id,
                    "fields": "id,caption,media_type,media_url,permalink,timestamp",
                    "access_token": token,
                })
            )
            media = json.loads(_http_get(media_url, timeout=10).decode("utf-8"))
            for post in media.get("data", [])[:8]:
                cap = _clean_text(post.get("caption", ""), 260) or f"#{tag} Instagram post"
                title = cap[:110]
                pub_dt = _parse_date(post.get("timestamp"))
                img = post.get("media_url", "") if post.get("media_type") == "IMAGE" else ""
                rec: dict[str, Any] = {
                    "id": hashlib.sha256(str(post.get("id", "")).encode("utf-8")).hexdigest()[:16],
                    "title": title,
                    "summary": cap,
                    "source": f"Instagram #{tag}",
                    "source_type": "instagram",
                    "lang": "te" if _is_telugu(cap) else "en",
                    "category": _classify(title, cap),
                    "url": post.get("permalink", ""),
                    "image_url": img,
                    "media_label": post.get("media_type", "IG Post"),
                    "published_at": pub_dt.isoformat(),
                    "is_new": False,
                }
                score, is_breaking = _score_item(rec)
                rec["score"] = score
                rec["is_breaking"] = is_breaking
                hook, ig_cap = _build_default_caption(rec)
                rec["ig_hook"] = hook
                rec["ig_caption"] = ig_cap
                results.append(rec)
        return results, {"name": "Instagram Graph API (Official)", "ok": True, "count": len(results)}
    except Exception as exc:
        return [], {"name": "Instagram Graph API (Official)", "ok": False, "count": 0, "error": str(exc)[:100]}


def enrich_with_gemini(items: list[dict[str, Any]]) -> str:
    """Optional Gemini REST enrichment for new items (uses GEMINI_API_KEY)."""
    api_key = os.getenv("GEMINI_API_KEY", "").strip()
    if not api_key or not items:
        return "rule-based"

    # Enrich up to 15 highest-priority items per run to keep latency/cost tiny
    batch = sorted(items, key=lambda x: (x["is_new"], x["score"], x["published_at"]), reverse=True)[:15]
    compact = [
        {"id": x["id"], "title": x["title"], "summary": x["summary"], "source": x["source"], "lang": x["lang"]}
        for x in batch
    ]
    prompt = (
        "You are a fast Instagram news editor for a Visakhapatnam (Vizag) updates page.\n"
        "For each item below, return a JSON array of objects with exact keys:\n"
        "id, summary_en (1 crisp sentence in English, translating Telugu if needed), "
        "category (Weather|Traffic/Civic|Crime/Safety|Events/Culture|Tourism|Navy/Defence|Business/Tech|Politics|General), "
        "score (integer 1-10 for local IG shareability), "
        "ig_hook (punchy <12 word opening line), "
        "ig_caption (ready-to-post short Instagram caption with credit line and 5 Vizag hashtags).\n\n"
        f"Items:\n{json.dumps(compact, ensure_ascii=False)}"
    )
    model = os.getenv("GEMINI_MODEL", "gemini-2.5-flash")
    endpoint = f"https://generativelanguage.googleapis.com/v1beta/models/{model}:generateContent?key={urllib.parse.quote(api_key)}"
    body = json.dumps({
        "contents": [{"parts": [{"text": prompt}]}],
        "generationConfig": {"responseMimeType": "application/json", "temperature": 0.3},
    }).encode("utf-8")
    req = urllib.request.Request(endpoint, data=body, headers={"Content-Type": "application/json"}, method="POST")
    try:
        with urllib.request.urlopen(req, timeout=25, context=SSL_CTX) as resp:
            data = json.loads(resp.read().decode("utf-8"))
        text = data["candidates"][0]["content"]["parts"][0]["text"]
        enriched = json.loads(text)
        by_id = {str(e["id"]): e for e in enriched if isinstance(e, dict) and "id" in e}
        for item in items:
            upd = by_id.get(item["id"])
            if not upd:
                continue
            if upd.get("summary_en"):
                item["summary"] = str(upd["summary_en"]).strip()
            if upd.get("category"):
                item["category"] = str(upd["category"]).strip()
            if isinstance(upd.get("score"), (int, float)):
                item["score"] = max(1, min(10, int(upd["score"])))
                item["is_breaking"] = item["score"] >= 8
            if upd.get("ig_hook"):
                item["ig_hook"] = str(upd["ig_hook"]).strip()
            if upd.get("ig_caption"):
                item["ig_caption"] = str(upd["ig_caption"]).strip()
        return "gemini"
    except Exception as exc:
        print(f"[warn] Gemini enrichment skipped: {exc}")
        return "rule-based"


def send_telegram_alerts(new_items: list[dict[str, Any]]) -> int:
    """Optional Telegram Bot mobile push alerts for new breaking Vizag items."""
    token = os.getenv("TELEGRAM_BOT_TOKEN", "").strip()
    chat_id = os.getenv("TELEGRAM_CHAT_ID", "").strip()
    if not token or not chat_id or not new_items:
        return 0

    sent = 0
    to_send = sorted(new_items, key=lambda x: (x["score"], x["published_at"]), reverse=True)[:8]
    for item in to_send:
        tag = "🔥 HOT" if item["score"] >= 8 else "📍 Vizag"
        kind = {"video": "📹 Video", "instagram": "📸 IG", "x": "💬 X"}.get(item["source_type"], "📰 News")
        text = (
            f"{tag} | {kind} | {item['category']}\n\n"
            f"<b>{html.escape(item['title'])}</b>\n"
            f"{html.escape(item.get('summary') or '')}\n\n"
            f"Source: {html.escape(item['source'])}\n"
            f"🔗 <a href=\"{html.escape(item['url'])}\">Open source</a>"
        )
        try:
            if item.get("image_url"):
                endpoint = f"https://api.telegram.org/bot{token}/sendPhoto"
                payload = {
                    "chat_id": chat_id,
                    "photo": item["image_url"],
                    "caption": text[:1020],
                    "parse_mode": "HTML",
                }
            else:
                endpoint = f"https://api.telegram.org/bot{token}/sendMessage"
                payload = {
                    "chat_id": chat_id,
                    "text": text[:4000],
                    "parse_mode": "HTML",
                    "disable_web_page_preview": False,
                }
            req = urllib.request.Request(
                endpoint,
                data=json.dumps(payload).encode("utf-8"),
                headers={"Content-Type": "application/json"},
                method="POST",
            )
            with urllib.request.urlopen(req, timeout=10, context=SSL_CTX):
                sent += 1
        except Exception as exc:
            print(f"[warn] Telegram send failed: {exc}")
    return sent


def _load_json(path: Path, default: Any) -> Any:
    if path.exists():
        try:
            return json.loads(path.read_text(encoding="utf-8"))
        except Exception:
            return default
    return default


def run() -> dict[str, Any]:
    DATA_DIR.mkdir(parents=True, exist_ok=True)
    seen_map: dict[str, str] = _load_json(SEEN_PATH, {})
    prev_payload: dict[str, Any] = _load_json(UPDATES_PATH, {"items": []})
    is_first_run = not bool(seen_map)

    collected: list[dict[str, Any]] = []
    source_status: list[dict[str, Any]] = []

    for feed in config.FEEDS:
        items, status = fetch_rss_feed(feed)
        collected.extend(items)
        source_status.append(status)
        print(f"[feed] {status['name']}: {'OK' if status['ok'] else 'ERR'} ({status['count']})")

    ig_items, ig_status = fetch_instagram_graph_api()
    if ig_status is not None:
        collected.extend(ig_items)
        source_status.append(ig_status)
        print(f"[feed] {ig_status['name']}: {'OK' if ig_status['ok'] else 'ERR'} ({ig_status['count']})")

    # Deduplicate by normalized title key and ID
    deduped: list[dict[str, Any]] = []
    seen_keys: set[str] = set()
    # Sort newest first so we keep the freshest / richest duplicate
    collected.sort(key=lambda x: (bool(x.get("image_url")), x["published_at"]), reverse=True)
    for item in collected:
        tkey = _normalize_title_key(item["title"])
        if item["id"] in seen_keys or (tkey and tkey in seen_keys):
            continue
        seen_keys.add(item["id"])
        if tkey:
            seen_keys.add(tkey)
        deduped.append(item)

    # Best-effort og:image enrichment for direct article URLs missing photos
    og_fetched = 0
    for item in deduped:
        if og_fetched >= config.MAX_OG_FETCH_PER_RUN:
            break
        if not item.get("image_url") and item.get("url") and "news.google.com" not in item["url"]:
            og_fetched += 1
            img = _fetch_og_image(item["url"])
            if img:
                item["image_url"] = img
                item["score"], item["is_breaking"] = _score_item(item)

    # Merge with previous items so rolling feed stays rich across quiet 30-min cycles
    now_iso = datetime.now(timezone.utc).isoformat()
    cutoff_iso = (datetime.now(timezone.utc) - timedelta(hours=config.MAX_AGE_HOURS)).isoformat()

    new_items: list[dict[str, Any]] = []
    for item in deduped:
        if item["id"] not in seen_map:
            item["is_new"] = True
            seen_map[item["id"]] = now_iso
            new_items.append(item)
        else:
            item["is_new"] = False

    merged_by_id: dict[str, dict[str, Any]] = {}
    for old in prev_payload.get("items", []):
        if str(old.get("published_at", "")) >= cutoff_iso:
            old["is_new"] = False
            merged_by_id[str(old["id"])] = old
    for item in deduped:
        merged_by_id[item["id"]] = item

    all_items = sorted(
        merged_by_id.values(),
        key=lambda x: (x.get("published_at", ""), x.get("score", 0)),
        reverse=True,
    )[: config.MAX_ITEMS_STORED]

    ai_mode = enrich_with_gemini(new_items if new_items else all_items[:10])

    # Avoid spamming Telegram with 100 items on very first seed run
    tg_sent = 0
    if not is_first_run and new_items:
        tg_sent = send_telegram_alerts(new_items)

    # Prune old seen IDs (keep last 2000)
    if len(seen_map) > 2000:
        sorted_seen = sorted(seen_map.items(), key=lambda kv: kv[1], reverse=True)[:2000]
        seen_map = dict(sorted_seen)

    payload = {
        "meta": {
            "generated_at": now_iso,
            "interval_minutes": config.INTERVAL_MINUTES,
            "ai_mode": ai_mode,
            "total_sources": len(source_status),
            "new_count": len(new_items),
            "telegram_sent": tg_sent,
            "source_status": source_status,
        },
        "items": all_items,
    }

    SEEN_PATH.write_text(json.dumps(seen_map, indent=2), encoding="utf-8")
    UPDATES_PATH.write_text(json.dumps(payload, indent=2, ensure_ascii=False), encoding="utf-8")
    render_html(payload, DASHBOARD_PATH)
    print(f"[done] total={len(all_items)} new={len(new_items)} ai_mode={ai_mode} telegram_sent={tg_sent}")
    return payload


if __name__ == "__main__":
    run()
