import requests
from datetime import datetime, timedelta
from urllib.parse import quote

SEARCH_URL = "https://en.wikipedia.org/w/api.php"
PAGEVIEWS_URL = (
    "https://wikimedia.org/api/rest_v1/metrics/pageviews/per-article"
    "/en.wikipedia/all-access/all-agents/{title}/daily/{start}/{end}"
)
HEADERS = {"User-Agent": "TrendReportBot/1.0 (UM Media Studies research)"}

# Known fallback articles for common topics
_FALLBACK_TITLES = {
    "pickleball": "Pickleball",
}


def _fetch_pageviews(title: str, days: int) -> dict:
    """Fetch pageview data for a known article title."""
    encoded = quote(title.replace(" ", "_"), safe="")
    end = datetime.utcnow()
    start = end - timedelta(days=days)

    rp = requests.get(
        PAGEVIEWS_URL.format(
            title=encoded,
            start=start.strftime("%Y%m%d"),
            end=end.strftime("%Y%m%d"),
        ),
        headers=HEADERS,
        timeout=10,
    )
    rp.raise_for_status()
    items = rp.json().get("items", [])
    views = [item["views"] for item in items]
    total = sum(views)

    mid = len(views) // 2
    first_half = sum(views[:mid]) if mid else 0
    second_half = sum(views[mid:]) if mid else total
    if first_half == 0:
        direction = "flat"
    elif second_half > first_half * 1.15:
        direction = "growing"
    elif second_half < first_half * 0.85:
        direction = "declining"
    else:
        direction = "flat"

    return {
        "top_article": title,
        "total_views": total,
        "pageviews": [{"date": item["timestamp"][:8], "views": item["views"]} for item in items],
        "trend_direction": direction,
    }


def fetch(topic: str, days: int = 7) -> dict:
    try:
        # Strategy 1: opensearch with full topic
        r = requests.get(
            SEARCH_URL,
            params={"action": "opensearch", "search": topic, "limit": 5, "format": "json"},
            headers=HEADERS,
            timeout=10,
        )
        r.raise_for_status()
        _, titles, _, _ = r.json()

        if titles:
            title = titles[0]
            data = _fetch_pageviews(title, days)
            return {"ok": True, "data": data, "error": ""}

        # Strategy 2: try known fallback titles based on primary keyword
        primary_kw = topic.split()[0].lower()
        if primary_kw in _FALLBACK_TITLES:
            fallback = _FALLBACK_TITLES[primary_kw]
            data = _fetch_pageviews(fallback, days)
            data["fallback_used"] = True
            return {"ok": True, "data": data, "error": ""}

        # Strategy 3: search with just the first word (broader match)
        first_word = topic.split()[0]
        r2 = requests.get(
            SEARCH_URL,
            params={"action": "opensearch", "search": first_word, "limit": 5, "format": "json"},
            headers=HEADERS,
            timeout=10,
        )
        r2.raise_for_status()
        _, titles2, _, _ = r2.json()

        if titles2:
            title = titles2[0]
            data = _fetch_pageviews(title, days)
            data["broadened_search"] = True
            return {"ok": True, "data": data, "error": ""}

        return {
            "ok": True,
            "data": {"top_article": "", "total_views": 0, "pageviews": [], "trend_direction": "flat"},
            "error": "no matching articles",
        }
    except Exception as e:
        return {"ok": False, "data": {}, "error": str(e)}
