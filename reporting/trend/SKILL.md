---
name: trend-report
description: Use when a student wants a trend analysis or PR/comms brief on a topic. Triggers on phrases like "run a trend report on [topic]", "trend analysis on [topic]", "what's trending about [topic]", "PR brief on [topic]", "brief me on [topic] trend". Outputs a structured HTML PR brief backed by live data from two zero-key sources plus qualitative web research.
capabilities:
  - web_search
  - bash
  - read_file
  - write_file
permissions:
  network: true
inputs:
  topic:
    type: string
    description: Topic keyword or phrase (e.g. "mental health Malaysia", "AI regulation")
    required: true
  days:
    type: integer
    description: Time window in days
    required: false
    default: 7
  region:
    type: string
    description: ISO country code for regional context
    required: false
    default: MY
---

# Trend Report — PR/Comms Brief

Fetches live trend data from two zero-key sources (Wikipedia, RSS), enriches with qualitative web research, scores four dimensions (Momentum, Platform Breadth, Sentiment & Risk, Stakeholder Landscape), and outputs an HTML PR brief. Student speaks in natural language; agent handles all data fetching and scoring.

## When to use
- Student asks for a trend analysis on a topic
- Student wants a PR/comms brief to pitch to a client or lecturer
- Student needs to justify why a topic is worth covering now

## Inputs
| Input | How to provide | Required |
|---|---|---|
| Topic | Natural language phrase | Yes |
| Days | Optional — defaults to 7 | No |
| Region | Optional ISO code — defaults to MY | No |
| Images | Add `trend_images` array + per-article `image` field to findings JSON (see Step 3b) | No |

## Outputs
- `assets/outputs/<slug>-trend-metrics.json` — raw fetcher data
- `assets/outputs/<slug>-trend-findings.json` — scored findings
- `assets/outputs/<slug>-trend-report.html` — HTML report (open in browser)

---

## Workflow — follow every step in order

### Step 1 — Collect input

Extract the topic keyword from the student's message. Set:
- `TOPIC` = the keyword phrase (e.g. `"mental health Malaysia"`)
- `SLUG` = kebab-case slug, max 50 chars (e.g. `mental-health-malaysia`)
- `DAYS` = 7 (default) or as specified
- `REGION` = `MY` (default) or as specified

---

### Step 2 — Run quantitative analyzer

```bash
python3 reporting/trend/analyze.py "$TOPIC" \
  --days $DAYS \
  --region $REGION \
  --output "assets/outputs/${SLUG}-trend-metrics.json"
```

Read `assets/outputs/${SLUG}-trend-metrics.json`. For each source note:
- `sources.wikipedia.ok` — did it succeed? `data.trend_direction` — growing/flat/declining? `data.total_views`?
- `sources.rss.ok` — `data.article_count`, `data.local_hit`, `data.international_hit`

If a source returned `ok: false`, note the error — score that dimension with partial credit and document the gap in findings.json.

If dependencies are missing:
```bash
pip3 install requests feedparser Jinja2
```

---

### Step 3 — Qualitative enrichment (you do this)

Use WebSearch to find the 3 most recent major-outlet articles on the topic. For each extract:
- Headline and publication name
- Key stakeholders quoted (names, organisations, roles)
- Editorial stance: `neutral` / `alarmist` / `supportive` / `investigative`

Use these to:
- Write `qualitative.framing_summary` (2–3 sentences on how media is framing this topic)
- Populate `qualitative.key_stakeholders` (list of names/orgs mentioned)
- Set `qualitative.editorial_stance`
- Apply Sentiment & Risk override (±5 pts) if top-article framing clearly contradicts the overall tone — document the reason in `qualitative.sentiment_override_reason`

---

### Step 3b — Collect images (optional but recommended)

Two image slots feed the report. Both are optional; the report renders fine without them.

1. **Per-article thumbnails** — for each article in `qualitative.top_articles`, grab its `<meta og:image>`:
   ```bash
   curl -sL "<article-url>" | grep -i 'og:image' | head -1
   ```
   Put the URL in that article's `image` field. Hotlink URLs are fine (the report loads them remotely; broken ones auto-hide).

2. **Visual context gallery** — 2–4 topic photos for the `trend_images` array. Either:
   - Pull more `og:image` URLs from coverage, OR
   - Use Unsplash for clean topic visuals:
     ```bash
     .venv/bin/python3 poster/generate/unsplash.py --query "<topic>" --count 3 --out assets/outputs/<slug>-imgs/
     ```
     Read the generated `_candidates.json` for the photo URLs + attribution, then put each `url` in `trend_images` with a `caption` crediting the photographer.

---

### Step 4 — Score four dimensions

#### Dimension 1 — Momentum (0–25)
Base from RSS article frequency and web search result volume:
- Web search returns 10+ relevant articles in 7 days: **25**
- 5–10 articles: **18**
- 2–5 articles: **10**
- 0–1 articles: **5**

Wikipedia modifier: `trend_direction == "growing"` → +3; `"declining"` → –3; `"flat"` → 0. Cap at 25.

#### Dimension 2 — Platform Breadth (0–25)
A source "hits" if it returns ≥1 result matching the topic. Count sources that hit:
- 2 sources: **25** | 1 source: **15** | 0 sources: **5**
- Bonus +2 if RSS has both `local_hit: true` AND `international_hit: true` (cap at 25)
- Bonus +3 if web search finds coverage across 5+ distinct outlets (cap at 25)

#### Dimension 3 — Sentiment & Risk (0–25)
From qualitative assessment of web search results:
- Coverage predominantly neutral/positive: **25**
- Mildly critical or mixed: **18**
- Moderately negative: **10**
- Hostile/crisis-framed: **5**
- Apply qualitative override ±5 if warranted; document reason in `qualitative.sentiment_override_reason`

#### Dimension 4 — Stakeholder Landscape (0–25)
From web search results + `qualitative.key_stakeholders`:
- 3+ geographies + 5+ distinct actors: **25**
- 2 geographies + 3–5 actors: **15**
- 1 geography + <3 actors: **8**
- MY or any SEA country mentioned in coverage (MY SG ID TH PH VN BN MM KH LA TL): +2 bonus (cap at 25)

**Grade:** A≥85, B≥70, C≥55, D≥40, F<40

---

### Step 5 — Compile findings JSON

Write `assets/outputs/${SLUG}-trend-findings.json`:

```json
{
  "trend_images": [
    {"url": "https://example.com/photo.jpg", "alt": "Description", "caption": "Optional caption / credit"}
  ],
  "metadata": {
    "topic": "<topic>",
    "slug": "<slug>",
    "days": 7,
    "region": "MY",
    "analyzed_at": "<ISO datetime from metrics.json>"
  },
  "scores": {
    "momentum": 0,
    "platform_breadth": 0,
    "sentiment_risk": 0,
    "stakeholder_landscape": 0,
    "total": 0,
    "grade": "?"
  },
  "sources": {
    "wikipedia": {"ok": true, "data": {"top_article": "", "total_views": 0, "trend_direction": "flat"}},
    "rss": {"ok": true, "data": {"article_count": 0, "local_hit": false, "international_hit": false, "headlines": []}}
  },
  "qualitative": {
    "top_articles": [],
    "framing_summary": "",
    "key_stakeholders": [],
    "editorial_stance": "neutral",
    "sentiment_override": null,
    "sentiment_override_reason": ""
  },
  "pr_implications": {
    "critical": [],
    "recommended": [],
    "watch": []
  }
}
```

Populate `sources` from `metrics.json`. Populate `scores`, `qualitative`, and `pr_implications` from your analysis.

Each `qualitative.top_articles` entry takes `{"title": "", "url": "", "source": "", "image": "<og:image url, optional>"}`. `trend_images` and any `image` fields are optional (see Step 3b) — leave them empty to skip images.

PR implications must be specific and actionable:
- Critical: "Coverage is predominantly crisis-framed. Client should issue a proactive statement within 48 hours before the narrative solidifies."
- Not: "Monitor the situation."

---

### Step 6 — Generate HTML report

```bash
python3 reporting/trend/build_report.py \
  "assets/outputs/${SLUG}-trend-findings.json" \
  "assets/outputs/${SLUG}-trend-report.html"
```

---

### Step 7 — Deliver to student

Tell the student:
1. Overall score and grade
2. Top 2 critical PR implications
3. Report path: `assets/outputs/${SLUG}-trend-report.html` — open in browser

Keep verbal summary to 4 sentences or fewer.

---

## Scoring quick-reference

| Score | Grade | Meaning |
|---|---|---|
| 85–100 | A | Strong trend — ready to build client brief |
| 70–84  | B | Solid signal with identifiable gaps |
| 55–69  | C | Emerging — monitor 1–2 more weeks |
| 40–54  | D | Weak signal — refine the topic |
| 0–39   | F | No clear trend detected |

## SEA country codes (Dimension 4 bonus)
`MY SG ID TH PH VN BN MM KH LA TL`

## Dependencies (install once)
```bash
pip3 install requests feedparser Jinja2
```
