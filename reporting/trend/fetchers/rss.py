import time
import feedparser
from datetime import datetime, timedelta, timezone

FEEDS = {
    "local": [
        ("FMT", "https://www.freemalaysiatoday.com/feed/"),
        ("The Star", "https://www.thestar.com.my/rss/news"),
        ("Malay Mail", "https://www.malaymail.com/feed"),
        ("Malaysiakini", "https://www.malaysiakini.com/news.rss"),
        ("Bernama", "https://www.bernama.com/en/rss/news.php"),
        ("NST", "https://www.nst.com.my/news.rss"),
        ("Astro Awani", "https://www.astroawani.com/rss/berita-malaysia"),
    ],
    "international": [
        ("BBC", "http://feeds.bbci.co.uk/news/rss.xml"),
        ("Reuters", "https://feeds.reuters.com/reuters/topNews"),
        ("ESPN", "https://www.espn.com/espn/rss/news"),
        ("Sky Sports", "https://www.skysports.com/rss/12040.xml"),
    ],
    "sports": [
        ("The Star Sport", "https://www.thestar.com.my/rss/sport"),
        ("NST Sport", "https://www.nst.com.my/sports.rss"),
        ("Malay Mail Sport", "https://www.malaymail.com/feed/sports"),
    ],
}


def fetch(topic: str, days: int = 7) -> dict:
    cutoff = datetime.now(tz=timezone.utc) - timedelta(days=days)
    keywords = [w.lower() for w in topic.split() if len(w) > 2]
    # Primary keyword is the first significant word (e.g., "pickleball")
    primary_kw = keywords[0] if keywords else ""

    articles = []
    local_hit = False
    international_hit = False

    for group, feed_list in FEEDS.items():
        for name, url in feed_list:
            try:
                d = feedparser.parse(url)
                for entry in d.entries:
                    title = entry.get("title", "")
                    summary = entry.get("summary", "")
                    text = (title + " " + summary).lower()

                    # Matching: primary keyword must match; secondary keywords are optional (OR for others)
                    if not primary_kw or primary_kw not in text:
                        continue

                    # Secondary keywords: at least one should appear for relevance, but not required
                    # This broadens matching while still requiring the core topic
                    secondary_match = any(kw in text for kw in keywords[1:]) if len(keywords) > 1 else True

                    pub = entry.get("published_parsed") or entry.get("updated_parsed")
                    if pub:
                        pub_dt = datetime.fromtimestamp(time.mktime(pub), tz=timezone.utc)
                        if pub_dt < cutoff:
                            continue
                    articles.append({
                        "source": name,
                        "group": group,
                        "title": title,
                        "url": entry.get("link", ""),
                        "secondary_match": secondary_match,
                    })
                    # Prioritise articles with secondary matches for hit flags
                    if not secondary_match:
                        continue
                    if group in ("local", "sports"):
                        local_hit = True
                    else:
                        international_hit = True
            except Exception:
                continue

    # If we got articles but no local_hit from secondary match, set it from primary-only matches
    if articles and not local_hit:
        for a in articles:
            if a["group"] in ("local", "sports"):
                local_hit = True
                break
    if articles and not international_hit:
        for a in articles:
            if a["group"] == "international":
                international_hit = True
                break

    # Sort: secondary matches first, then by source
    articles.sort(key=lambda a: (0 if a["secondary_match"] else 1, a["source"]))

    return {
        "ok": True,
        "data": {
            "article_count": len(articles),
            "local_hit": local_hit,
            "international_hit": international_hit,
            "headlines": [a["title"] for a in articles[:10]],
        },
        "error": "",
    }
