"""Generates a self-contained, mobile-first HTML dashboard for Vizag 30-Min News Radar."""

from __future__ import annotations

import html
import json
from datetime import datetime, timezone, timedelta
from pathlib import Path
from typing import Any

IST = timezone(timedelta(hours=5, minutes=30))


def _format_ist(iso_str: str) -> str:
    try:
        dt = datetime.fromisoformat(iso_str.replace("Z", "+00:00"))
        return dt.astimezone(IST).strftime("%d %b, %I:%M %p IST")
    except Exception:
        return iso_str or "Recently"


def _safe_url(url: str | None) -> str:
    if not url:
        return ""
    u = url.strip()
    if u.startswith(("https://", "http://")):
        return u
    return ""


def render_html(payload: dict[str, Any], output_path: Path | None = None) -> str:
    """Render the self-contained HTML dashboard from the agent payload."""
    items = payload.get("items", [])
    meta = payload.get("meta", {})
    generated_at = meta.get("generated_at", datetime.now(timezone.utc).isoformat())
    generated_ist = _format_ist(generated_at)

    # Escape JSON safely for embedding inside <script type="application/json">
    safe_items: list[dict[str, Any]] = []
    for item in items:
        safe_items.append({
            "id": str(item.get("id", "")),
            "title": str(item.get("title", "")),
            "summary": str(item.get("summary", "")),
            "source": str(item.get("source", "Web")),
            "source_type": str(item.get("source_type", "news")),  # news | video | instagram | x
            "lang": str(item.get("lang", "en")),
            "category": str(item.get("category", "General")),
            "url": _safe_url(item.get("url")),
            "image_url": _safe_url(item.get("image_url")),
            "media_label": str(item.get("media_label", "Article")),
            "published_at": str(item.get("published_at", generated_at)),
            "published_ist": _format_ist(str(item.get("published_at", generated_at))),
            "score": int(item.get("score", 5)),
            "is_new": bool(item.get("is_new", False)),
            "is_breaking": bool(item.get("is_breaking", False)),
            "ig_caption": str(item.get("ig_caption", "")),
            "ig_hook": str(item.get("ig_hook", "")),
        })

    data_json = json.dumps(
        {
            "meta": {
                "generated_at": generated_at,
                "generated_ist": generated_ist,
                "interval_minutes": int(meta.get("interval_minutes", 30)),
                "ai_mode": str(meta.get("ai_mode", "rule-based")),
                "total_sources": int(meta.get("total_sources", 0)),
                "new_count": int(meta.get("new_count", 0)),
                "source_status": meta.get("source_status", []),
            },
            "items": safe_items,
        },
        ensure_ascii=False,
    ).replace("</", "<\\/")

    total_count = len(safe_items)
    video_count = sum(1 for i in safe_items if i["source_type"] == "video")
    ig_count = sum(1 for i in safe_items if i["source_type"] == "instagram")
    photo_count = sum(1 for i in safe_items if i["image_url"])
    new_count = sum(1 for i in safe_items if i["is_new"])
    ai_badge = "Gemini AI Enriched" if meta.get("ai_mode") == "gemini" else "Live Feed + Auto Caption"

    doc = f"""<!doctype html>
<html lang="en">
<head>
  <meta charset="utf-8">
  <meta name="viewport" content="width=device-width, initial-scale=1, viewport-fit=cover">
  <meta name="color-scheme" content="light dark">
  <title>Vizag 30-Min News &amp; Media Radar</title>
  <style>
    :root {{
      --bg-light: #f4f7f9;
      --bg-dark: #0c141a;
      --surface-light: #ffffff;
      --surface-dark: #13202a;
      --surface-muted-light: #eaf0f4;
      --surface-muted-dark: #1a2b38;
      --border-light: #c8d6df;
      --border-dark: #2c4354;
      --text-light: #10202b;
      --text-dark: #edf4f8;
      --muted-light: #495f6e;
      --muted-dark: #9eb4c4;
      --brand-light: #00667a;
      --brand-dark: #4fd1e8;
      --brand-on-light: #ffffff;
      --brand-on-dark: #052028;
      --hot-light: #b8291e;
      --hot-dark: #ff8b7d;
      --hot-bg-light: #fdeceb;
      --hot-bg-dark: #3f1816;
      --ig-light: #9e1f63;
      --ig-dark: #ff85c0;
      --ig-bg-light: #fae9f2;
      --ig-bg-dark: #3c142a;
      --yt-light: #a61c1c;
      --yt-dark: #ff8a80;
      --yt-bg-light: #fcebea;
      --yt-bg-dark: #3d1715;
      --ok-light: #126140;
      --ok-dark: #6de2a9;
      --ok-bg-light: #e4f7ee;
      --ok-bg-dark: #123325;

      --bg: var(--bg-light);
      --surface: var(--surface-light);
      --surface-muted: var(--surface-muted-light);
      --border: var(--border-light);
      --text: var(--text-light);
      --muted: var(--muted-light);
      --brand: var(--brand-light);
      --brand-on: var(--brand-on-light);
      --hot: var(--hot-light);
      --hot-bg: var(--hot-bg-light);
      --ig: var(--ig-light);
      --ig-bg: var(--ig-bg-light);
      --yt: var(--yt-light);
      --yt-bg: var(--yt-bg-light);
      --ok: var(--ok-light);
      --ok-bg: var(--ok-bg-light);
      --radius: 14px;
      color-scheme: light dark;
      accent-color: var(--brand);
    }}

    @media (prefers-color-scheme: dark) {{
      :root {{
        --bg: var(--bg-dark);
        --surface: var(--surface-dark);
        --surface-muted: var(--surface-muted-dark);
        --border: var(--border-dark);
        --text: var(--text-dark);
        --muted: var(--muted-dark);
        --brand: var(--brand-dark);
        --brand-on: var(--brand-on-dark);
        --hot: var(--hot-dark);
        --hot-bg: var(--hot-bg-dark);
        --ig: var(--ig-dark);
        --ig-bg: var(--ig-bg-dark);
        --yt: var(--yt-dark);
        --yt-bg: var(--yt-bg-dark);
        --ok: var(--ok-dark);
        --ok-bg: var(--ok-bg-dark);
      }}
    }}

    @supports (color: light-dark(white, black)) {{
      :root {{
        --bg: light-dark(var(--bg-light), var(--bg-dark));
        --surface: light-dark(var(--surface-light), var(--surface-dark));
        --surface-muted: light-dark(var(--surface-muted-light), var(--surface-muted-dark));
        --border: light-dark(var(--border-light), var(--border-dark));
        --text: light-dark(var(--text-light), var(--text-dark));
        --muted: light-dark(var(--muted-light), var(--muted-dark));
        --brand: light-dark(var(--brand-light), var(--brand-dark));
        --brand-on: light-dark(var(--brand-on-light), var(--brand-on-dark));
        --hot: light-dark(var(--hot-light), var(--hot-dark));
        --hot-bg: light-dark(var(--hot-bg-light), var(--hot-bg-dark));
        --ig: light-dark(var(--ig-light), var(--ig-dark));
        --ig-bg: light-dark(var(--ig-bg-light), var(--ig-bg-dark));
        --yt: light-dark(var(--yt-light), var(--yt-dark));
        --yt-bg: light-dark(var(--yt-bg-light), var(--yt-bg-dark));
        --ok: light-dark(var(--ok-light), var(--ok-dark));
        --ok-bg: light-dark(var(--ok-bg-light), var(--ok-bg-dark));
      }}
    }}

    @media (forced-colors: active) {{
      :root {{
        --bg: Canvas;
        --surface: Canvas;
        --surface-muted: Canvas;
        --border: CanvasText;
        --text: CanvasText;
        --muted: GrayText;
        --brand: Highlight;
        --brand-on: HighlightText;
      }}
    }}

    *, *::before, *::after {{ box-sizing: border-box; }}

    html {{
      font-family: system-ui, -apple-system, "Segoe UI", Roboto, "Noto Sans Telugu", sans-serif;
      background: var(--bg);
      color: var(--text);
      line-height: 1.45;
      -webkit-text-size-adjust: 100%;
    }}

    body {{
      margin: 0;
      min-height: 100dvh;
      padding-bottom: max(2rem, env(safe-area-inset-bottom));
    }}

    .shell {{
      max-width: 1120px;
      margin: 0 auto;
      padding: 0.9rem 1rem 2rem;
    }}

    /* Header */
    .topbar {{
      display: flex;
      flex-wrap: wrap;
      align-items: flex-start;
      justify-content: space-between;
      gap: 0.75rem;
      padding: 0.25rem 0 0.9rem;
      border-bottom: 1px solid var(--border);
    }}

    .brand-row {{
      display: flex;
      align-items: center;
      gap: 0.6rem;
    }}

    .pulse-dot {{
      width: 10px;
      height: 10px;
      border-radius: 50%;
      background: var(--ok);
      flex: 0 0 auto;
      box-shadow: 0 0 0 4px var(--ok-bg);
    }}

    h1 {{
      margin: 0;
      font-size: clamp(1.25rem, 1rem + 1.1vw, 1.8rem);
      letter-spacing: -0.02em;
      line-height: 1.15;
    }}

    .subtitle {{
      margin: 0.25rem 0 0;
      font-size: 0.87rem;
      color: var(--muted);
    }}

    .status-pills {{
      display: flex;
      flex-wrap: wrap;
      gap: 0.45rem;
      align-items: center;
    }}

    .pill {{
      display: inline-flex;
      align-items: center;
      gap: 0.35rem;
      padding: 0.3rem 0.65rem;
      border-radius: 999px;
      border: 1px solid var(--border);
      background: var(--surface);
      font-size: 0.78rem;
      font-weight: 600;
      color: var(--text);
      white-space: nowrap;
    }}

    .pill--ok {{
      background: var(--ok-bg);
      color: var(--ok);
      border-color: transparent;
    }}

    /* Stats strip */
    .stats {{
      display: grid;
      grid-template-columns: repeat(auto-fit, minmax(110px, 1fr));
      gap: 0.55rem;
      margin: 0.9rem 0;
    }}

    .stat {{
      background: var(--surface);
      border: 1px solid var(--border);
      border-radius: 12px;
      padding: 0.6rem 0.75rem;
    }}

    .stat strong {{
      display: block;
      font-size: 1.25rem;
      line-height: 1.1;
      font-variant-numeric: tabular-nums;
    }}

    .stat span {{
      font-size: 0.76rem;
      color: var(--muted);
    }}

    /* Toolbar */
    .controls {{
      position: sticky;
      top: 0;
      z-index: 20;
      background: var(--bg);
      padding: 0.6rem 0 0.75rem;
      border-bottom: 1px solid var(--border);
      margin-bottom: 1rem;
      display: flex;
      flex-direction: column;
      gap: 0.55rem;
    }}

    .search-row {{
      display: flex;
      gap: 0.5rem;
      align-items: center;
      flex-wrap: wrap;
    }}

    .search-input {{
      flex: 1 1 200px;
      min-height: 42px;
      border-radius: 10px;
      border: 1px solid var(--border);
      background: var(--surface);
      color: var(--text);
      padding: 0.5rem 0.85rem;
      font-size: 0.95rem;
    }}

    .search-input:focus-visible {{
      outline: 2px solid var(--brand);
      outline-offset: 1px;
    }}

    .toggle-btn {{
      min-height: 42px;
      padding: 0 0.85rem;
      border-radius: 10px;
      border: 1px solid var(--border);
      background: var(--surface);
      color: var(--text);
      font-size: 0.84rem;
      font-weight: 600;
      cursor: pointer;
      display: inline-flex;
      align-items: center;
      gap: 0.35rem;
      white-space: nowrap;
    }}

    .toggle-btn[aria-pressed="true"] {{
      background: var(--brand);
      color: var(--brand-on);
      border-color: var(--brand);
    }}

    .tabs {{
      display: flex;
      gap: 0.4rem;
      overflow-x: auto;
      padding-bottom: 2px;
      scrollbar-width: thin;
    }}

    .tab {{
      flex: 0 0 auto;
      min-height: 36px;
      padding: 0.35rem 0.8rem;
      border-radius: 999px;
      border: 1px solid var(--border);
      background: var(--surface);
      color: var(--text);
      font-size: 0.82rem;
      font-weight: 600;
      cursor: pointer;
      display: inline-flex;
      align-items: center;
      gap: 0.35rem;
    }}

    .tab[aria-pressed="true"] {{
      background: var(--brand);
      color: var(--brand-on);
      border-color: var(--brand);
    }}

    .tab:focus-visible, .btn:focus-visible, .toggle-btn:focus-visible, summary:focus-visible {{
      outline: 2px solid var(--brand);
      outline-offset: 2px;
    }}

    /* Feed Grid */
    .feed {{
      display: grid;
      grid-template-columns: repeat(auto-fill, minmax(min(100%, 310px), 1fr));
      gap: 0.9rem;
    }}

    /* Card following Modern Web Guidance: direct region children + container query */
    .card {{
      container-type: inline-size;
      display: flex;
      flex-direction: column;
      gap: 0.65rem;
      background: var(--surface);
      border: 1px solid var(--border);
      border-radius: var(--radius);
      overflow: hidden;
      padding: 0 0 0.9rem;
      position: relative;
      transition: border-color 0.15s ease, transform 0.15s ease;
    }}

    .card:not(:has(> img)) {{
      padding-top: 0.9rem;
    }}

    .card > header,
    .card > div.card-content,
    .card > footer {{
      padding-inline: 0.95rem;
    }}

    .card > img {{
      width: 100%;
      aspect-ratio: 16 / 9;
      object-fit: cover;
      display: block;
      background: var(--surface-muted);
    }}

    .card:has(a.card-link:hover) {{
      border-color: var(--brand);
    }}

    .card:has(a.card-link:focus-visible) {{
      outline: 2px solid var(--brand);
      outline-offset: 2px;
    }}

    .card a.card-link {{
      color: var(--text);
      text-decoration: none;
    }}

    .card a.card-link:focus-visible {{
      outline: none;
    }}

    .card a.card-link::after {{
      content: "";
      position: absolute;
      inset: 0;
    }}

    .card:has(a.card-link) a:not(.card-link),
    .card:has(a.card-link) button,
    .card:has(a.card-link) details,
    .card:has(a.card-link) summary {{
      position: relative;
      z-index: 1;
    }}

    .meta-row {{
      display: flex;
      flex-wrap: wrap;
      align-items: center;
      gap: 0.35rem;
      margin-bottom: 0.45rem;
    }}

    .badge {{
      display: inline-flex;
      align-items: center;
      gap: 0.25rem;
      padding: 0.18rem 0.5rem;
      border-radius: 6px;
      font-size: 0.72rem;
      font-weight: 700;
      background: var(--surface-muted);
      color: var(--text);
    }}

    .badge--hot {{ background: var(--hot-bg); color: var(--hot); }}
    .badge--video {{ background: var(--yt-bg); color: var(--yt); }}
    .badge--instagram {{ background: var(--ig-bg); color: var(--ig); }}
    .badge--new {{ background: var(--ok-bg); color: var(--ok); }}

    .card h2 {{
      margin: 0;
      font-size: 1rem;
      line-height: 1.32;
      font-weight: 700;
      word-break: break-word;
    }}

    .source-line {{
      margin: 0.35rem 0 0;
      font-size: 0.78rem;
      color: var(--muted);
      display: flex;
      justify-content: space-between;
      gap: 0.5rem;
      flex-wrap: wrap;
    }}

    .card-content {{
      display: flex;
      flex-direction: column;
      gap: 0.55rem;
      flex: 1 1 auto;
    }}

    .summary {{
      margin: 0;
      font-size: 0.88rem;
      color: var(--muted);
    }}

    details.ig-box {{
      border: 1px solid var(--border);
      border-radius: 10px;
      background: var(--surface-muted);
      padding: 0.5rem 0.7rem;
    }}

    details.ig-box summary {{
      cursor: pointer;
      font-size: 0.8rem;
      font-weight: 700;
      color: var(--brand);
      list-style: none;
    }}

    details.ig-box summary::-webkit-details-marker {{ display: none; }}

    details.ig-box pre {{
      margin: 0.5rem 0 0;
      white-space: pre-wrap;
      word-break: break-word;
      font-family: inherit;
      font-size: 0.81rem;
      color: var(--text);
      line-height: 1.42;
    }}

    .card > footer {{
      display: flex;
      flex-wrap: wrap;
      gap: 0.45rem;
      margin-top: auto;
      padding-top: 0.15rem;
    }}

    .btn {{
      min-height: 36px;
      padding: 0.35rem 0.7rem;
      border-radius: 8px;
      border: 1px solid var(--border);
      background: var(--surface);
      color: var(--text);
      font-size: 0.8rem;
      font-weight: 600;
      text-decoration: none;
      cursor: pointer;
      display: inline-flex;
      align-items: center;
      gap: 0.3rem;
    }}

    .btn--primary {{
      background: var(--brand);
      color: var(--brand-on);
      border-color: var(--brand);
    }}

    .empty {{
      grid-column: 1 / -1;
      text-align: center;
      padding: 2.5rem 1rem;
      background: var(--surface);
      border: 1px dashed var(--border);
      border-radius: var(--radius);
      color: var(--muted);
    }}

    .sources-panel {{
      margin-top: 1.5rem;
      padding: 0.9rem 1rem;
      background: var(--surface);
      border: 1px solid var(--border);
      border-radius: var(--radius);
    }}

    .sources-panel summary {{
      cursor: pointer;
      font-weight: 700;
      font-size: 0.92rem;
    }}

    .source-list {{
      display: grid;
      grid-template-columns: repeat(auto-fill, minmax(220px, 1fr));
      gap: 0.5rem;
      margin-top: 0.75rem;
      font-size: 0.8rem;
    }}

    .source-chip {{
      padding: 0.45rem 0.65rem;
      border-radius: 8px;
      border: 1px solid var(--border);
      background: var(--surface-muted);
      display: flex;
      justify-content: space-between;
      gap: 0.4rem;
    }}

    .note {{
      margin: 0.9rem 0 0;
      font-size: 0.8rem;
      color: var(--muted);
    }}

    .toast {{
      position: fixed;
      left: 50%;
      bottom: max(1rem, env(safe-area-inset-bottom));
      transform: translateX(-50%);
      background: var(--text);
      color: var(--surface);
      padding: 0.55rem 1rem;
      border-radius: 999px;
      font-size: 0.85rem;
      font-weight: 600;
      z-index: 100;
      box-shadow: 0 8px 24px rgba(0, 0, 0, 0.25);
    }}

    .toast[hidden] {{ display: none; }}

    .sr-only {{
      position: absolute;
      width: 1px;
      height: 1px;
      overflow: hidden;
      clip: rect(0, 0, 0, 0);
      white-space: nowrap;
    }}
  </style>
</head>
<body>
  <main class="shell">
    <header class="topbar">
      <div>
        <div class="brand-row">
          <span class="pulse-dot" aria-hidden="true"></span>
          <h1>Vizag 30-Min News Radar</h1>
        </div>
        <p class="subtitle">Last run: {html.escape(generated_ist)} &middot; Next check: <span id="countdown">30:00</span></p>
      </div>
      <div class="status-pills">
        <span class="pill pill--ok">{html.escape(ai_badge)}</span>
        <span class="pill" id="refresh-pill">Every 30 min</span>
      </div>
    </header>

    <section class="stats" aria-label="Feed summary">
      <div class="stat"><strong>{total_count}</strong><span>Total Vizag Items</span></div>
      <div class="stat"><strong>{new_count}</strong><span>New This Cycle</span></div>
      <div class="stat"><strong>{video_count}</strong><span>Source Videos</span></div>
      <div class="stat"><strong>{ig_count}</strong><span>IG Public Posts</span></div>
      <div class="stat"><strong>{photo_count}</strong><span>With Photos</span></div>
    </section>

    <section class="controls" aria-label="Filter news">
      <div class="search-row">
        <label for="search" class="sr-only">Search Vizag news</label>
        <input id="search" class="search-input" type="search" placeholder="Search RK Beach, Metro, Utsav, rain, traffic..." autocomplete="off">
        <button id="media-only" class="toggle-btn" type="button" aria-pressed="false">Photos/Media only</button>
      </div>
      <div class="tabs" role="toolbar" aria-label="Source and language filters">
        <button class="tab" type="button" data-filter="all" aria-pressed="true">All</button>
        <button class="tab" type="button" data-filter="breaking" aria-pressed="false">Breaking / Hot</button>
        <button class="tab" type="button" data-filter="video" aria-pressed="false">Videos</button>
        <button class="tab" type="button" data-filter="instagram" aria-pressed="false">Instagram</button>
        <button class="tab" type="button" data-filter="news" aria-pressed="false">News Sites</button>
        <button class="tab" type="button" data-filter="x" aria-pressed="false">X Posts</button>
        <button class="tab" type="button" data-filter="te" aria-pressed="false">Telugu</button>
        <button class="tab" type="button" data-filter="en" aria-pressed="false">English</button>
      </div>
    </section>

    <section id="feed" class="feed" aria-live="polite"></section>

    <details class="sources-panel">
      <summary>Connected live sources &amp; Instagram note</summary>
      <div id="source-list" class="source-list"></div>
      <p class="note">
        News sites, Telugu feeds, YouTube video links, X posts, and publicly indexed Instagram posts are gathered automatically every 30 minutes via RSS/public feeds.
        To pull direct posts/Reels from specific Instagram Business/Creator accounts or hashtags, add <code>IG_ACCESS_TOKEN</code> and <code>IG_USER_ID</code> (official Meta Graph API) in GitHub Secrets.
        Add <code>GEMINI_API_KEY</code> for AI Telugu→English translation &amp; sharp Instagram hooks, and <code>TELEGRAM_BOT_TOKEN</code> + <code>TELEGRAM_CHAT_ID</code> for instant mobile push alerts.
      </p>
    </details>
  </main>

  <div id="toast" class="toast" role="status" aria-live="polite" hidden></div>

  <script id="radar-data" type="application/json">{data_json}</script>
  <script>
    (() => {{
      const payload = JSON.parse(document.getElementById('radar-data').textContent || '{{}}');
      const items = Array.isArray(payload.items) ? payload.items : [];
      const meta = payload.meta || {{}};
      const feedEl = document.getElementById('feed');
      const searchEl = document.getElementById('search');
      const mediaOnlyBtn = document.getElementById('media-only');
      const countdownEl = document.getElementById('countdown');
      const toastEl = document.getElementById('toast');
      const sourceListEl = document.getElementById('source-list');
      const tabBtns = Array.from(document.querySelectorAll('.tab'));

      let activeFilter = 'all';
      let mediaOnly = false;
      let toastTimer = null;

      function showToast(msg) {{
        toastEl.textContent = msg;
        toastEl.hidden = false;
        clearTimeout(toastTimer);
        toastTimer = setTimeout(() => {{ toastEl.hidden = true; }}, 2200);
      }}

      function copyText(text, label) {{
        if (navigator.clipboard && navigator.clipboard.writeText) {{
          navigator.clipboard.writeText(text).then(() => showToast(label)).catch(() => fallbackCopy(text, label));
        }} else {{
          fallbackCopy(text, label);
        }}
      }}

      function fallbackCopy(text, label) {{
        const ta = document.createElement('textarea');
        ta.value = text;
        ta.style.position = 'fixed';
        ta.style.opacity = '0';
        document.body.appendChild(ta);
        ta.select();
        try {{
          document.execCommand('copy');
          showToast(label);
        }} catch {{
          showToast('Copy unavailable');
        }}
        ta.remove();
      }}

      function relAge(iso) {{
        const t = Date.parse(iso);
        if (Number.isNaN(t)) return '';
        const diffMin = Math.max(0, Math.round((Date.now() - t) / 60000));
        if (diffMin < 1) return 'Just now';
        if (diffMin < 60) return `${{diffMin}}m ago`;
        const h = Math.floor(diffMin / 60);
        if (h < 24) return `${{h}}h ago`;
        return `${{Math.floor(h / 24)}}d ago`;
      }}

      function makeBadge(text, cls) {{
        const s = document.createElement('span');
        s.className = cls ? `badge ${{cls}}` : 'badge';
        s.textContent = text;
        return s;
      }}

      function matches(item, q) {{
        if (mediaOnly && !item.image_url && item.source_type !== 'video' && item.source_type !== 'instagram') {{
          return false;
        }}
        if (activeFilter === 'breaking' && !item.is_breaking && item.score < 8) return false;
        if (activeFilter === 'video' && item.source_type !== 'video') return false;
        if (activeFilter === 'instagram' && item.source_type !== 'instagram') return false;
        if (activeFilter === 'news' && item.source_type !== 'news') return false;
        if (activeFilter === 'x' && item.source_type !== 'x') return false;
        if (activeFilter === 'te' && item.lang !== 'te') return false;
        if (activeFilter === 'en' && item.lang !== 'en') return false;
        if (q) {{
          const hay = `${{item.title}} ${{item.summary}} ${{item.source}} ${{item.category}}`.toLowerCase();
          if (!hay.includes(q)) return false;
        }}
        return true;
      }}

      function renderCard(item) {{
        const article = document.createElement('article');
        article.className = 'card';

        if (item.image_url) {{
          const img = document.createElement('img');
          img.src = item.image_url;
          img.alt = item.title;
          img.loading = 'lazy';
          img.decoding = 'async';
          img.referrerPolicy = 'no-referrer';
          img.addEventListener('error', () => {{ img.remove(); }});
          article.appendChild(img);
        }}

        const header = document.createElement('header');
        const metaRow = document.createElement('div');
        metaRow.className = 'meta-row';

        if (item.is_new) metaRow.appendChild(makeBadge('NEW', 'badge--new'));
        if (item.is_breaking || item.score >= 8) metaRow.appendChild(makeBadge(`HOT ${{item.score}}/10`, 'badge--hot'));

        if (item.source_type === 'video') metaRow.appendChild(makeBadge('Video', 'badge--video'));
        else if (item.source_type === 'instagram') metaRow.appendChild(makeBadge('Instagram', 'badge--instagram'));
        else if (item.source_type === 'x') metaRow.appendChild(makeBadge('X Post', ''));
        else metaRow.appendChild(makeBadge('News', ''));

        metaRow.appendChild(makeBadge(item.lang === 'te' ? 'TE' : 'EN', ''));
        if (item.category) metaRow.appendChild(makeBadge(item.category, ''));
        header.appendChild(metaRow);

        const h2 = document.createElement('h2');
        if (item.url) {{
          const a = document.createElement('a');
          a.className = 'card-link';
          a.href = item.url;
          a.target = '_blank';
          a.rel = 'noopener noreferrer';
          a.textContent = item.title;
          h2.appendChild(a);
        }} else {{
          h2.textContent = item.title;
        }}
        header.appendChild(h2);

        const srcLine = document.createElement('p');
        srcLine.className = 'source-line';
        const srcSpan = document.createElement('span');
        srcSpan.textContent = item.source;
        const timeSpan = document.createElement('span');
        const age = relAge(item.published_at);
        timeSpan.textContent = age ? `${{age}} · ${{item.published_ist}}` : item.published_ist;
        srcLine.append(srcSpan, timeSpan);
        header.appendChild(srcLine);
        article.appendChild(header);

        const content = document.createElement('div');
        content.className = 'card-content';
        if (item.summary && item.summary !== item.title) {{
          const p = document.createElement('p');
          p.className = 'summary';
          p.textContent = item.summary;
          content.appendChild(p);
        }}
        if (item.ig_caption) {{
          const details = document.createElement('details');
          details.className = 'ig-box';
          const summary = document.createElement('summary');
          summary.textContent = 'Instagram Caption & Hook';
          const pre = document.createElement('pre');
          pre.textContent = item.ig_caption;
          details.append(summary, pre);
          content.appendChild(details);
        }}
        article.appendChild(content);

        const footer = document.createElement('footer');
        if (item.ig_caption) {{
          const capBtn = document.createElement('button');
          capBtn.type = 'button';
          capBtn.className = 'btn btn--primary';
          capBtn.textContent = 'Copy IG Caption';
          capBtn.addEventListener('click', () => copyText(item.ig_caption, 'Caption copied!'));
          footer.appendChild(capBtn);
        }}
        if (item.url) {{
          const copyLinkBtn = document.createElement('button');
          copyLinkBtn.type = 'button';
          copyLinkBtn.className = 'btn';
          copyLinkBtn.textContent = 'Copy Link';
          copyLinkBtn.addEventListener('click', () => copyText(item.url, 'Source link copied!'));
          footer.appendChild(copyLinkBtn);
        }}
        article.appendChild(footer);

        return article;
      }}

      function render() {{
        const q = searchEl.value.trim().toLowerCase();
        const filtered = items.filter((it) => matches(it, q));
        feedEl.replaceChildren();
        if (!filtered.length) {{
          const empty = document.createElement('div');
          empty.className = 'empty';
          empty.textContent = 'No Vizag stories match that filter right now. Try another tab or clear search.';
          feedEl.appendChild(empty);
          return;
        }}
        const frag = document.createDocumentFragment();
        for (const it of filtered) frag.appendChild(renderCard(it));
        feedEl.appendChild(frag);
      }}

      function renderSources() {{
        const statuses = Array.isArray(meta.source_status) ? meta.source_status : [];
        sourceListEl.replaceChildren();
        for (const st of statuses) {{
          const chip = document.createElement('div');
          chip.className = 'source-chip';
          const name = document.createElement('span');
          name.textContent = st.name;
          const cnt = document.createElement('strong');
          cnt.textContent = st.ok ? `${{st.count}} items` : 'skipped';
          chip.append(name, cnt);
          sourceListEl.appendChild(chip);
        }}
      }}

      function updateCountdown() {{
        const intervalMs = (Number(meta.interval_minutes) || 30) * 60 * 1000;
        const gen = Date.parse(meta.generated_at);
        if (Number.isNaN(gen)) return;
        const nextAt = gen + intervalMs;
        let rem = Math.max(0, Math.floor((nextAt - Date.now()) / 1000));
        if (rem === 0) {{
          countdownEl.textContent = 'Due now';
          return;
        }}
        const m = String(Math.floor(rem / 60)).padStart(2, '0');
        const s = String(rem % 60).padStart(2, '0');
        countdownEl.textContent = `${{m}}:${{s}}`;
      }}

      tabBtns.forEach((btn) => {{
        btn.addEventListener('click', () => {{
          activeFilter = btn.dataset.filter || 'all';
          tabBtns.forEach((b) => b.setAttribute('aria-pressed', String(b === btn)));
          render();
        }});
      }});

      mediaOnlyBtn.addEventListener('click', () => {{
        mediaOnly = !mediaOnly;
        mediaOnlyBtn.setAttribute('aria-pressed', String(mediaOnly));
        render();
      }});

      searchEl.addEventListener('input', render);

      renderSources();
      render();
      updateCountdown();
      setInterval(updateCountdown, 1000);
    }})();
  </script>
</body>
</html>
"""
    if output_path is not None:
        output_path.parent.mkdir(parents=True, exist_ok=True)
        output_path.write_text(doc, encoding="utf-8")
    return doc
