---
name: poster-audit
description: Use when a student wants to audit, grade, or get feedback on a poster they have designed. Triggers on phrases like "check my poster", "audit my poster", "grade my poster design", "give feedback on my poster", or "run poster audit on [file]". Outputs a structured HTML report with scores for color, typography, layout, and platform compliance.
capabilities:
  - bash
  - read_file
  - write_file
permissions:
  network: false
inputs:
  poster:
    type: file
    description: Finished poster image (PNG, JPG, or PDF)
    required: true
  platform:
    type: string
    description: "ig-post | ig-story | fb-cover | x-header | print-a3"
    required: false
    default: ig-post
  language:
    type: string
    description: "en | bm | zh | mixed"
    required: false
    default: mixed
  brand_kit:
    type: string
    description: "Optional: hex colors of brand palette (comma-separated, e.g. #FF0000,#FFFFFF)"
    required: false
---

# Poster Audit Report

Audits a student-designed poster across four dimensions: color, typography, layout & composition, and platform/element compliance. Output is a structured HTML report saved to `assets/outputs/`.

## When to use
- Student submits a poster and asks for feedback or a grade
- Pre-submission check before printing or publishing
- Peer review workflow for design assignments

## Inputs
| Input | How to provide | Required |
|---|---|---|
| Poster image | File path (PNG/JPG) or PDF | Yes |
| Platform | `ig-post` / `ig-story` / `fb-cover` / `x-header` / `print-a3` | No (default: ig-post) |
| Language | `en` / `bm` / `zh` / `mixed` | No (default: mixed) |
| Brand kit | Comma-separated hex codes | No |

## Output
- `assets/outputs/<stem>-poster-audit-report.html` — full HTML report (open in browser)
- `assets/outputs/<stem>-metrics.json` — raw quantitative metrics
- `assets/outputs/<stem>-findings.json` — compiled findings (input to HTML builder)
- `assets/outputs/<stem>-saliency.png` — saliency heatmap (embedded in report)

---

## Workflow — follow every step in order

### Step 1 — Collect input

Set `POSTER` to the poster file path (e.g. `assets/samples/my-poster.png`).
Set `STEM` to the filename without extension (e.g. `my-poster`).
Set `PLATFORM` to the target platform (default: `ig-post`).

---

### Step 2 — Run quantitative analyzer

```bash
.venv/bin/python3 reporting/poster/analyze.py "$POSTER" \
  --output "assets/outputs/${STEM}-metrics.json" \
  --platform "$PLATFORM"
```

Read the output JSON. Note:
- `color.rule_6030_10.ok` — is 60-30-10 distribution within tolerance?
- `color.harmony.type` — what harmony type was detected?
- `color.cultural_notes` — any Malaysian/SEA colour flags?
- `wcag` — which text-background pairs fail WCAG AA?
- `platform_check.ar_match` — does aspect ratio match platform?
- `whitespace_pct` — is there enough breathing room?
- `saliency.rule_of_thirds_hit` — does attention land on a third?
- `faces` — any faces detected? Where?
- `ocr.items` — what text was extracted?
- `ocr.spell_issues` — spelling/grammar flags from LanguageTool (`[{word, suggestion, context, block_index}]`)
- `text_density_pct` — is the poster text-heavy?
- `balance.symmetry_score` — 0–100; how evenly visual weight is distributed
- `balance.balance_type` — `symmetric` / `asymmetric-intentional` / `unbalanced`
- `balance.left_weight`, `balance.right_weight`, `balance.top_weight`, `balance.bottom_weight` — weight fractions per quadrant

If dependencies are missing, run `bash setup.sh` from the repo root.

**Note on PaddleOCR:** First run downloads ~1GB of model weights. If it fails or times out, skip OCR — note `ocr.error` in findings and assess text visually in Step 3.

---

### Step 3 — View the poster

Read the poster image file directly. You can view images. Examine it carefully — you will perform qualitative analysis that the Python script cannot.

---

### Step 4 — Qualitative analysis (you do this)

Using the poster image + metrics JSON, assess the following. Be specific and direct.

#### 4a. Visual hierarchy
Read the poster top-to-bottom. Identify what reads as H1 (headline), H2 (subheadline), and body copy.
- Is H1 the dominant typographic element?
- Is there a clear size step between H1 → H2 → body (each ≥1.25× smaller)?
- Does the eye naturally prioritize the most important information first?

Set `typography.hierarchy_ok: true/false` and write `typography.hierarchy_notes`.

#### 4b. Reading flow
- **Landscape / wide format (FB cover, X header):** expect Z-pattern — top-left → top-right → bottom-left → bottom-right
- **Portrait / square (IG post, IG story, print A3):** expect F-pattern or top-to-bottom scan
- Does the poster's element placement support this flow?

Set `layout.reading_flow` to `Z-pattern` / `F-pattern` / `centre-weighted` / `scattered`.

#### 4c. Alignment and proximity
- Are related elements (headline + subhead, logo + tagline) grouped tighter than unrelated elements?
- Are text blocks aligned to a consistent edge (left, right, or centre — not mixed)?
- Are there any obvious misalignments that break the visual grid?

List specific issues in `layout.alignment_issues`.

#### 4d. Typography — font family estimate
Based on visual inspection, estimate how many distinct font families are used.
A single font with weight/style variations (bold, italic) counts as ONE family.

Set `typography.font_family_count` (override the default of 1 if you see more families).

#### 4e. Platform safe zone assessment
Check if any key element (headline, logo, face) sits inside the safe zone margin specified for the platform:
- `ig-post`: 50px safe zone all sides
- `ig-story`: 250px top + 250px bottom (UI elements cover these areas)
- `fb-cover`: 100px all sides
- `x-header`: 60px all sides
- `print-a3`: 3mm bleed + 5mm safe

List violations in `platform.safe_zone_issues`.

#### 4f. Brand kit diff (if provided)
If brand_kit was provided, compare each extracted color cluster (`color.clusters[*].hex`) to the brand palette visually. Flag clusters that appear clearly off-brand.

Add to `color.issues` if relevant.

#### 4g. Score assignment
Score each dimension out of 25:

**Color (0–25)**
- 60-30-10 within tolerance: +8 (partial: deviations 15–25% = +4)
- Recognizable harmony (not discordant): +7
- WCAG AA pass rate ≥80%: +6 (deduct 1 per additional fail, min 0)
- No unintentional cultural colour flags: +4

**Typography (0–25)**
- ≤2 font families: +8 (3 families = +4, 4+ = +0)
- Visual hierarchy maintained (H1 ≥ 1.5× H2): +8
- Text density ≤20%: +5 (21–30% = +2, >30% = +0)
- No OCR spelling errors: +4

**Layout (0–25)**
- Whitespace ≥10%: +7 (5–9% = +3, <5% = +0)
- Saliency peak on rule-of-thirds: +8
- Reading flow appropriate for format: +6
- Alignment + Balance (combined): +4
  - `balance.symmetry_score` ≥ 80 AND no alignment issues: +4
  - `balance.symmetry_score` ≥ 60 OR only 1 alignment issue: +2
  - `balance.symmetry_score` < 60 AND 2+ alignment issues: +0

**Platform & Elements (0–25)**
- Aspect ratio matches platform: +8
- DPI adequate (≥300 for print, ≥72 for screen): +8
- Key elements clear of safe zone: +5
- Face in safe zone if present (or no face — full marks): +4

Total: 0–100
Grade: A≥85, B≥70, C≥55, D≥40, F<40

---

### Step 5 — Compile findings JSON

Create `assets/outputs/${STEM}-findings.json` with this exact schema:

```json
{
  "metadata": {
    "title": "<filename or poster title>",
    "platform": "<platform label>",
    "language": "mixed",
    "analyzed_at": "<ISO datetime>"
  },
  "scores": {
    "color": 0,
    "typography": 0,
    "layout": 0,
    "platform_elements": 0,
    "total": 0,
    "grade": "?"
  },
  "basic": {
    "width": 0,
    "height": 0,
    "dpi_x": 72,
    "aspect_ratio": "1:1",
    "file_size_kb": 0
  },
  "color": {
    "clusters": [],
    "rule_6030_10": {"ok": true, "deviations": [], "distribution": []},
    "harmony": {"type": "complementary", "description": ""},
    "temperature": {"warm_pct": 0.0, "cool_pct": 0.0},
    "wcag": [],
    "cultural_notes": [],
    "issues": []
  },
  "typography": {
    "font_family_count": 1,
    "text_density_pct": 0.0,
    "hierarchy_ok": true,
    "hierarchy_notes": "",
    "issues": []
  },
  "layout": {
    "whitespace_pct": 0.0,
    "saliency": {
      "peak_x_pct": 0.0,
      "peak_y_pct": 0.0,
      "rule_of_thirds_hit": false,
      "heatmap_saved": ""
    },
    "balance": {
      "symmetry_score": 0,
      "balance_type": "symmetric",
      "left_weight": 0.0,
      "right_weight": 0.0,
      "top_weight": 0.0,
      "bottom_weight": 0.0
    },
    "reading_flow": "F-pattern",
    "alignment_issues": [],
    "issues": []
  },
  "platform": {
    "platform": "<label>",
    "platform_key": "ig-post",
    "target_w": 1080,
    "target_h": 1080,
    "actual_w": 0,
    "actual_h": 0,
    "safe_zone_px": 50,
    "ar_match": true,
    "size_match": true,
    "safe_zone_issues": [],
    "issues": []
  },
  "faces": {
    "face_count": 0,
    "faces": [],
    "safe_zone_ok": true
  },
  "ocr": {
    "items": [],
    "total_blocks": 0,
    "spell_issues": [
      {"word": "", "suggestion": "", "context": "", "block_index": 0}
    ]
  },
  "recommendations": {
    "critical": [],
    "recommended": [],
    "polish": []
  }
}
```

Populate from:
- `metrics.json` → fill `basic`, `color` (clusters, rule_6030_10, harmony, temperature, wcag, cultural_notes), `layout.whitespace_pct`, `layout.saliency`, `layout.balance`, `platform`, `faces`, `ocr` (items, total_blocks, spell_issues)
- Your qualitative analysis → fill `typography`, `layout.reading_flow`, `layout.alignment_issues`, `color.issues`, `platform.safe_zone_issues`, `scores`, `recommendations`

Recommendations must be specific and actionable:
- Critical: "Aspect ratio is 4:3 but target is 1:1 — resize canvas to 1080×1080px before export."
- Not: "Fix the aspect ratio."

---

### Step 6 — Generate HTML report

```bash
.venv/bin/python3 reporting/poster/build_report.py \
  "assets/outputs/${STEM}-findings.json" \
  "assets/outputs/${STEM}-poster-audit-report.html" \
  "$POSTER"
```

The third argument embeds the poster as a thumbnail in the report header. Open the `.html` file in any browser. Print → Save as PDF to produce a PDF version.

---

### Step 7 — Deliver to student

Tell the student:
1. Overall score and grade
2. Top 3 critical issues (from recommendations.critical)
3. Path to the report: `assets/outputs/${STEM}-poster-audit-report.html` — open in browser

Keep the verbal summary to 5 sentences or fewer — the HTML report has the full detail.

---

## Scoring quick-reference

| Score | Grade | Meaning |
|---|---|---|
| 85–100 | A | Submission-ready, minor polish only |
| 70–84  | B | Solid design, specific fixes needed |
| 55–69  | C | Color or layout gaps — revise before submission |
| 40–54  | D | Multiple dimension failures |
| 0–39   | F | Foundational problems — redesign recommended |

## Platform safe zones quick-reference

| Platform | Dimensions | Safe zone | Notes |
|---|---|---|---|
| ig-post | 1080×1080px | 50px all sides | Square only |
| ig-story | 1080×1920px | 250px top + bottom | UI overlaps top/bottom |
| fb-cover | 820×312px | 100px all sides | Desktop crop differs from mobile |
| x-header | 1500×500px | 60px all sides | Profile pic covers bottom-left |
| print-a3 | 3508×4961px (300dpi) | 3mm bleed + 5mm safe | CMYK preferred |

## Domain knowledge applied

| Check | Standard | Tool |
|---|---|---|
| k-means palette | Design colour theory | scikit-learn (analyze.py) |
| 60-30-10 rule | Interior/graphic design convention | analyze.py |
| Color harmony | Itten's colour wheel theory | analyze.py |
| WCAG contrast | Web Content Accessibility Guidelines 2.1 | analyze.py |
| Cultural colour notes | Malaysian/SEA media norms | analyze.py + you |
| Visual hierarchy | Gestalt principles | You (Claude) |
| Reading flow | Z/F pattern UX research | You (Claude) |
| Rule of thirds | Composition theory | OpenCV saliency (analyze.py) |
| Face safe zone | Platform UI guidelines | MediaPipe (analyze.py) |
| OCR text extract | PaddleOCR (bilingual en/bm/zh) | analyze.py |
| Platform compliance | Platform publishing specs | analyze.py |

## Dependencies

Run once from the repo root:
```bash
bash setup.sh
```

`setup.sh` will ask whether to install PaddleOCR (optional, ~1 GB model download). PaddleOCR requires OpenJDK:
```bash
brew install openjdk@11
```

Use `.venv/bin/python3` to run all scripts, or `source .venv/bin/activate` first.
