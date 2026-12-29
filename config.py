"""Verified live Vizag news, video, and social source configuration."""

from __future__ import annotations

INTERVAL_MINUTES = 30
MAX_ITEMS_STORED = 120
MAX_AGE_HOURS = 72
MAX_OG_FETCH_PER_RUN = 18

# Keywords used to filter state/national feeds strictly for Vizag / Visakhapatnam relevance
VIZAG_KEYWORDS = (
    "vizag",
    "visakhapatnam",
    "visakha",
    "rushikonda",
    "kailasagiri",
    "rk beach",
    "araku",
    "lammasingi",
    "gajuwaka",
    "bheemili",
    "bhimili",
    "madhurawada",
    "anakapalle",
    "anakapalli",
    "mvp colony",
    "steel plant",
    "vsp",
    "gvmc",
    "simhachalam",
    "bhogapuram",
    "eastern naval",
    "waltair",
    "pendurthi",
    "atchutapuram",
    "విశాఖ",
    "విశాఖపట్నం",
    "రుషికొండ",
    "కైలాసగిరి",
    "అరకు",
    "లంబసింగి",
    "గాజువాక",
    "భీమిలి",
    "మధురవాడ",
    "అనకాపల్లి",
    "సింహాచలం",
    "భోగాపురం",
    "వైజాగ్",
)

# Verified working feeds (checked live on 2026-12-29)
FEEDS: list[dict] = [
    {
        "name": "The Hindu - Visakhapatnam",
        "url": "https://www.thehindu.com/news/cities/Visakhapatnam/feeder/default.rss",
        "source_type": "news",
        "lang": "en",
        "filter_vizag": True,
        "limit": 25,
    },
    {
        "name": "The Hindu - AP",
        "url": "https://www.thehindu.com/news/national/andhra-pradesh/feeder/default.rss",
        "source_type": "news",
        "lang": "en",
        "filter_vizag": True,
        "limit": 20,
    },
    {
        "name": "Deccan Chronicle",
        "url": "https://www.deccanchronicle.com/rss_feed/",
        "source_type": "news",
        "lang": "en",
        "filter_vizag": True,
        "limit": 15,
    },
    {
        "name": "TV9 Telugu",
        "url": "https://tv9telugu.com/feed",
        "source_type": "news",
        "lang": "te",
        "filter_vizag": True,
        "limit": 20,
    },
    {
        "name": "NTV Telugu",
        "url": "https://ntvtelugu.com/feed",
        "source_type": "news",
        "lang": "te",
        "filter_vizag": True,
        "limit": 20,
    },
    {
        "name": "Google News (EN) - Vizag",
        "url": "https://news.google.com/rss/search?q=Visakhapatnam+OR+Vizag+when:1d&hl=en-IN&gl=IN&ceid=IN:en",
        "source_type": "news",
        "lang": "en",
        "filter_vizag": False,
        "limit": 25,
    },
    {
        "name": "Google News (TE) - Vizag",
        "url": "https://news.google.com/rss/search?q=%E0%B0%B5%E0%B0%BF%E0%B0%B6%E0%B0%BE%E0%B0%96%E0%B0%AA%E0%B0%9F%E0%B1%8D%E0%B0%A8%E0%B0%82+OR+%E0%B0%B5%E0%B0%BF%E0%B0%B6%E0%B0%BE%E0%B0%96+when:1d&hl=te&gl=IN&ceid=IN:te",
        "source_type": "news",
        "lang": "te",
        "filter_vizag": False,
        "limit": 20,
    },
    {
        "name": "Yo! Vizag (Events & Local)",
        "url": "https://news.google.com/rss/search?q=site:yovizag.com+(Visakhapatnam+OR+Vizag+OR+Utsav)+when:7d&hl=en-IN&gl=IN&ceid=IN:en",
        "source_type": "news",
        "lang": "en",
        "filter_vizag": True,
        "drop_short_titles": True,
        "limit": 12,
    },
    {
        "name": "YouTube - Vizag News Videos",
        "url": "https://news.google.com/rss/search?q=Visakhapatnam+OR+Vizag+site:youtube.com+when:2d&hl=en-IN&gl=IN&ceid=IN:en",
        "source_type": "video",
        "lang": "te",
        "filter_vizag": False,
        "limit": 20,
    },
    {
        "name": "Instagram Public Index - Vizag",
        "url": "https://news.google.com/rss/search?q=Visakhapatnam+OR+Vizag+site:instagram.com+when:7d&hl=en-IN&gl=IN&ceid=IN:en",
        "source_type": "instagram",
        "lang": "en",
        "filter_vizag": False,
        "limit": 18,
    },
    {
        "name": "X Public Index - Vizag",
        "url": "https://news.google.com/rss/search?q=Visakhapatnam+OR+Vizag+site:x.com+when:3d&hl=en-IN&gl=IN&ceid=IN:en",
        "source_type": "x",
        "lang": "en",
        "filter_vizag": False,
        "limit": 12,
    },
]

# Category classification keywords (ASCII words matched on word boundaries)
CATEGORY_RULES: list[tuple[str, tuple[str, ...]]] = [
    ("Weather", ("rain", "rains", "rainfall", "cyclone", "imd", "weather", "heatwave", "storm", "fog", "winter", "temperature", "వర్షం", "తుఫాను", "వాతావరణ")),
    ("Traffic/Civic", ("traffic", "road", "bridge", "metro", "gvmc", "bus", "buses", "apsrtc", "train", "trains", "railway", "flight", "flights", "airport", "water", "power", "ట్రాఫిక్", "రైలు", "రైళ్లు", "బస్సు", "మెట్రో")),
    ("Crime/Safety", ("police", "arrest", "arrested", "murder", "accident", "crash", "killed", "fraud", "scam", "robbery", "drown", "drowned", "fire", "dead", "కేసు", "ప్రమాదం", "దొంగతనం", "పోలీస్", "మోసం")),
    ("Events/Culture", ("utsav", "mela", "festival", "concert", "show", "comedy", "marathon", "new year", "pongal", "sankranti", "exhibition", "ఉత్సవ్", "వేడుక", "మేళా", "జాతర")),
    ("Tourism", ("beach", "araku", "lammasingi", "kailasagiri", "rushikonda", "tourist", "tourists", "tourism", "coffee", "resort", "పర్యాటక", "అరకు", "బీచ్", "రుషికొండ")),
    ("Navy/Defence", ("navy", "naval", "coast guard", "submarine", "ship", "warship", "port", "నేవీ", "నౌక")),
    ("Business/Tech", ("google", "tech", "technology", "ai", "invest", "investment", "plant", "company", "startup", "economic", "cargo", "పెట్టుబడి", "పరిశ్రమ")),
    ("Politics", ("cm", "naidu", "jagan", "pawan", "mla", "mp", "tdp", "ysrcp", "janasena", "bjp", "congress", "minister", "government", "ప్రభుత్వం", "మంత్రి", "జగన్", "చంద్రబాబు")),
]

BREAKING_KEYWORDS = (
    "breaking", "live", "alert", "warning", "accident", "killed", "fire", "cyclone",
    "inaugurated", "opens", "announced", "launched", "banned", "closed", "fraud", "arrested", "scam", "disruption",
    "ఉత్సవ్", "ప్రమాదం", "హెచ్చరిక", "లైవ్", "కీలక నిర్ణయం", "విషాదం", "మోసం",
)
