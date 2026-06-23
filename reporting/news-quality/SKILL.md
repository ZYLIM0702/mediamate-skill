---
name: news-quality-report
description: Use when a student wants to audit, grade, or get feedback on a news article they have written. Triggers on phrases like "check my article", "audit my news report", "grade my news writing", "give feedback on my article", or "run news quality check on [file]". Outputs a structured HTML report with scores for structure, language, sourcing, and factual accuracy.
capabilities:
  - web_search
  - bash
  - read_file
  - write_file
permissions:
  network: true
inputs:
  article:
    type: file
    description: Student-written news article (.txt, .docx, or .pdf)
    required: true
  publication_type:
    type: string
    description: "online | print | broadcast"
    required: false
    default: online
  language:
    type: string
    description: "en | bm | mixed"
    required: false
    default: en
---

# News Quality Report

Audits a student-written news article across four dimensions: structure, language quality, source integrity, and factual accuracy. Output is a structured HTML report saved to `assets/outputs/`.

## When to use
- Student submits a news article and asks for feedback or a grade
- Pre-submission audit before handing to lecturer
- Peer review workflow for journalism assignments

## Inputs
| Input | How to provide | Required |
|---|---|---|
| Article text | File path (`.txt`, `.docx`, `.pdf`) or pasted directly | Yes |
| Article images | Add `article_images` array to findings JSON (see Step 5) | No |
| Assignment brief | Paste or describe | No |
| Publication type | `online` / `print` / `broadcast` | No (default: online) |
| Language | `en` / `bm` / `mixed` | No (default: en) |

## Output
- `assets/outputs/<article-stem>-news-quality-report.html` — full structured HTML report (open in browser, print to PDF from there)
- `assets/outputs/<article-stem>-metrics.json` — raw quantitative metrics
- `assets/outputs/<article-stem>-findings.json` — compiled findings (input to HTML builder)

---

## Workflow — follow every step in order

### Step 1 — Collect input

If the student pastes article text directly (no file), save it first:
```bash
cat > assets/samples/article.txt << 'EOF'
[pasted text here]
EOF
```

Set `ARTICLE=assets/samples/article.txt` (or their provided path).
Set `STEM` to the filename without extension (e.g. `article`).

---

### Step 2 — Run quantitative analyzer

```bash
.venv/bin/python3 reporting/news-quality/analyze.py "$ARTICLE" --output "assets/outputs/${STEM}-metrics.json"
```

Read the output JSON. Note all flagged values (`flag` fields that are not `"ok"`).

If packages are missing, run `bash setup.sh` from the repo root. Then re-run using `.venv/bin/python3`.

**Note on grammar results:** LanguageTool will flag Malaysian titles (Datuk, Datin, Menteri, Besar, Seri) and BM proper nouns as spelling errors — these are false positives. Ignore `MORFOLOGIK_RULE_EN_US` hits on known Malaysian/BM terms when compiling findings.

---

### Step 3 — Read the full article

Read the article text yourself. You will perform qualitative analysis that the Python script cannot.

---

### Step 3b — Collect article images (optional but recommended)

If the source article has images (e.g. from a URL), extract them:
1. Use `browser` or `curl` to find the article's `<meta og:image>` or `<figure>` images
2. Download or note the image URLs
3. These will be included in the findings JSON under `article_images` so the HTML report shows them alongside the article text

### Step 4 — Qualitative analysis (you do this)

Using the article text + metrics JSON, assess the following. Be honest and specific — this report is for the student's growth, not encouragement.

#### 4a. Inverted pyramid classification
Read each paragraph. Label it as:
- `lead` — most important facts, written for a reader who stops here
- `body` — supporting details, quotes, context
- `tail` — background, less critical info, safe to cut
- `off-topic` — tangential or unnecessary

A well-structured news article runs lead → body → tail with no off-topic sections.

#### 4b. Headline assessment
Grade the headline:
- `A` — active voice, accurate to body, specific, no clickbait
- `B` — mostly meets above, minor issue
- `C` — passive voice or vague
- `D/F` — misleading, clickbait, or absent

#### 4c. Tone & bias
Read the full article for:
- **Sentiment**: is the overall tone positive / negative / neutral?
- **Loaded phrases**: words with emotional charge beyond what facts require (e.g., "thugs", "crackdown", "invasion"). List each one.
- **Framing**: does the article center victims empowered vs. passive? Official narrative vs. community perspective? Flag imbalance.
- **3R sensitivity** (Malaysia context): flag any phrasing that could be read as insensitive on race, religion, or royalty.

#### 4d. Factual claim extraction + verification
Identify up to 8 specific, verifiable factual claims in the article (statistics, attributed events, named figures, dates). For each:
1. State the claim exactly as written
2. Search the web: `web_search("claim text")` — any working provider is fine. If `web_search` fails with a SearXNG error, set `tools.web.search.provider` in gateway config (e.g. `"duckduckgo"`, `"brave"`, `"tavily"`). DuckDuckGo is key-free but may hit bot-detection under rapid use; API-key providers (Brave, Tavily, Perplexity) are more reliable for batch fact-checking.
3. Label: `verified` / `unverified` / `contradicted` / `not-searchable`
4. Note the source if found, confidence level (high/medium/low)

#### 4e. Score assignment
Score each dimension out of 25:

**Structure (0–25)**
- Lead answers ≥4/5 W's: +8
- Lead ≤35 words: +4
- Inverted pyramid maintained: +8
- Headline grade A/B: +5

**Language (0–25)**
- FK Grade ≤10: +6
- Avg sentence ≤20 words: +6
- Passive voice ≤15%: +6
- Grammar errors: 0=+7, 1-3=+5, 4-7=+3, 8+=+0

**Sourcing (0–25)**
- Named sources ≥50%: +8
- Source diversity (≥2 types): +8
- No orphan claims: +5
- Quote-to-paraphrase balance: +4

**Accuracy (0–25)**
- All claims verified: 25 — deduct 4 per unverified, 8 per contradicted
- Minimum 0

Total: 0–100
Grade: A≥85, B≥70, C≥55, D≥40, F<40

---

### Step 5 — Compile findings JSON

Create `assets/outputs/${STEM}-findings.json` with this exact schema:

```json
{
  "article_images": [
    {
      "url": "https://example.com/photo.jpg",
      "alt": "Description of the image",
      "caption": "Optional caption text"
    }
  ],
  "metadata": {
    "title": "<headline or filename>",
    "publication_type": "online",
    "language": "English",
    "analyzed_at": "<ISO datetime>"
  },
  "scores": {
    "structure": 0,
    "language": 0,
    "sourcing": 0,
    "accuracy": 0,
    "total": 0,
    "grade": "?"
  },
  "structure": {
    "pyramid": [
      {"paragraph": 1, "label": "lead", "text": "<first 150 chars>"}
    ],
    "lead_5w1h": {"who": true, "what": true, "when": false, "where": true, "why_how": true},
    "lead_word_count": 0,
    "headline_grade": "B",
    "issues": ["<specific issue>"]
  },
  "readability": {
    "flesch_kincaid_grade": 0.0,
    "flesch_reading_ease": 0.0,
    "avg_sentence_length": 0.0,
    "passive_voice_pct": 0.0,
    "passive_examples": []
  },
  "basic": {
    "word_count": 0
  },
  "grammar": {
    "total_errors": 0,
    "by_category": {}
  },
  "sources": {
    "named_sources": [],
    "named_count": 0,
    "unnamed_count": 0,
    "unnamed_raw": [],
    "named_pct": 0.0,
    "diversity": {"official": 0, "expert": 0, "witness": 0, "document": 0}
  },
  "orphans": {
    "orphan_count": 0,
    "orphan_examples": []
  },
  "claims": [
    {
      "claim": "<exact claim text>",
      "status": "verified",
      "source": "<where verified>",
      "confidence": "high"
    }
  ],
  "tone": {
    "sentiment": "neutral",
    "loaded_phrases": [],
    "framing": "neutral",
    "notes": ""
  },
  "ap_style": {
    "issues": []
  },
  "passive": {
    "passive_pct": 0.0,
    "passive_examples": []
  },
  "recommendations": {
    "critical": [],
    "recommended": [],
    "polish": []
  }
}
```

Populate from:
- `metrics.json` → fill `readability`, `grammar`, `sources`, `orphans`, `passive`, `ap_style`, `basic`
- Your qualitative analysis → fill `structure`, `claims`, `tone`, `scores`, `recommendations`

Recommendations must be specific and actionable:
- Critical: "Lead paragraph missing 'when' — add the date/time of the event in the first sentence"
- Not: "Improve the lead"

---

### Step 6 — Generate HTML report

```bash
.venv/bin/python3 reporting/news-quality/build_report.py \
  "assets/outputs/${STEM}-findings.json" \
  "assets/outputs/${STEM}-news-quality-report.html" \
  "$ARTICLE"
```

The third argument (`$ARTICLE`) appends the original article text at the bottom of the report. Open the `.html` file in any browser. To produce a PDF, use the browser's Print → Save as PDF function.

---

### Step 7 — Deliver to student

Tell the student:
1. Overall score and grade
2. Top 3 critical issues (from recommendations.critical)
3. Path to the report: `assets/outputs/${STEM}-news-quality-report.html` — open in browser

Keep the verbal summary to 5 sentences or fewer — the PDF has the full detail.

---

## Scoring quick-reference

| Score | Grade | Meaning |
|---|---|---|
| 85–100 | A | Publication-ready with minor polish |
| 70–84  | B | Solid draft, specific fixes needed |
| 55–69  | C | Structure or sourcing gaps, revise before submission |
| 40–54  | D | Major issues in multiple dimensions |
| 0–39   | F | Foundational problems — recommend rewrite |

## Domain knowledge applied

| Check | Standard | Tool |
|---|---|---|
| Inverted pyramid | Journalism convention | You (Claude) |
| 5W1H lead | News writing standard | analyze.py + you |
| Flesch-Kincaid | Readability formula | textstat (analyze.py) |
| Passive voice | AP Style guidance | Regex (analyze.py) |
| Grammar | LanguageTool rules | language_tool_python (analyze.py) |
| AP Style | Associated Press Stylebook | analyze.py + you |
| Source attribution | SPJ Code of Ethics | Regex + you |
| Factual verification | Journalistic accuracy standard | WebSearch (you) |
| Tone/bias | Media bias frameworks | You (Claude) |
| 3R sensitivity | Malaysian media norms | You (Claude) |

## Dependencies

Run once from the repo root:
```bash
bash setup.sh
```

LanguageTool (used by `language-tool-python`) requires Java 11+:
```bash
brew install openjdk@11
```

Use `.venv/bin/python3` to run all scripts, or `source .venv/bin/activate` first.
