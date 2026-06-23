---
name: storyboard-video-analysis
description: Use when a student wants to analyse video frame quality, detect blurry or badly exposed frames, or pick the best thumbnail. Triggers on phrases like "check my frames", "best thumbnail", "frame quality", "blur detection", "which frame is sharpest", "analyse my video frames", "thumbnail picker". Accepts a video file or a folder of images.
capabilities:
  - bash
  - read_file
  - write_file
  - vision
permissions:
  network: false
inputs:
  input:
    type: file
    description: Video file (MP4/MOV/MKV) or folder of frame images (JPG/PNG)
    required: true
  top_n:
    type: integer
    description: Number of top thumbnail candidates to return
    required: false
    default: 3
  interval:
    type: integer
    description: Frame extraction interval in seconds (video input only)
    required: false
    default: 1
---

# Video Analysis — Frame Quality & Thumbnail Picker

Scores every frame for sharpness (Laplacian variance) and exposure (mean luminance), combines them into a composite score, and picks the top-N thumbnail candidates. Output is a scored HTML report with a frame gallery.

## When to use
- Student wants to know which frame to use as a YouTube/IG thumbnail
- Student wants to flag blurry or over/underexposed frames in their footage
- Quality-checking raw footage before editing

## Inputs
| Input | How to provide | Required |
|-------|----------------|----------|
| Video or frames | File path (video) or folder path (images) | Yes |
| Top N | Number of best frames to highlight | No (default: 3) |
| Interval | Seconds between extracted frames (video only) | No (default: 1) |

## Outputs
- `assets/outputs/<stem>-frame-scores.json` — per-frame metrics
- `assets/outputs/<stem>-va-findings.json` — compiled findings
- `assets/outputs/<stem>-va-report.html` — HTML report with frame gallery

---

## Workflow — follow every step in order

### Step 1 — Collect input

If input path is missing, ask: "What is the path to your video file or frames folder?"

Set variables:
- `INPUT` — video file or folder path
- `STEM` — filename without extension
- `TOP_N` — number of top candidates (default 3)
- `INTERVAL` — extraction interval in seconds (default 1)

---

### Step 2 — Run frame quality analyzer

```bash
.venv/bin/python3 storyboard/video-analysis/analyze.py "$INPUT" \
  --top-n $TOP_N \
  --interval $INTERVAL \
  --output "assets/outputs/${STEM}-frame-scores.json"
```

Read the output JSON. Note:
- `summary.blur_fail_count` — frames below blur threshold (100)
- `summary.exposure_fail_count` — frames outside 40–220 brightness
- `top_frames[*].path` — best thumbnail candidates

---

### Step 3 — View top frames (you do this)

Read the top-N frame image files. Examine each one visually. Confirm they are genuinely sharp and well-exposed, not false positives from the scorer.

---

### Step 4 — Qualitative review (you do this)

#### 4a. Thumbnail suitability
For each top frame, assess:
- Is the subject clearly visible and centred?
- Is the expression or action compelling?
- Is the background clean and uncluttered?
- Would this work as a thumbnail on the target platform?

Set `frames[i].thumbnail_ok: true/false` with notes.

#### 4b. Problematic frame patterns
- Are blurry frames clustered at a particular time (camera shake during a segment)?
- Are exposure failures consistent (bad lighting in one location)?

Note patterns in `summary.quality_notes`.

#### 4c. Score assignment

**Blur quality (0–25)**
- ≥90% frames above threshold (100): +25
- 75–90%: +18  |  50–75%: +10  |  <50%: +3

**Exposure quality (0–25)**
- ≥90% frames in ideal range (40–220): +25
- 75–90%: +18  |  50–75%: +10  |  <50%: +3

**Thumbnail selection (0–25)**
- Top-N frames all visually suitable: +25
- 2 suitable: +16  |  1 suitable: +8  |  0: +0

**Coverage (0–25)**
- Frames sampled across full duration (first, middle, last thirds all represented): +15
- Top frame genuinely best in its third: +10

Total: 0–100. Grade: A≥85, B≥70, C≥55, D≥40, F<40

---

### Step 5 — Compile findings JSON

Create `assets/outputs/${STEM}-va-findings.json`:

```json
{
  "metadata": {
    "title": "<filename>",
    "input_type": "video",
    "total_frames": 0,
    "duration_s": 0,
    "analyzed_at": "<ISO datetime>"
  },
  "scores": {
    "blur_quality": 0,
    "exposure_quality": 0,
    "thumbnail_selection": 0,
    "coverage": 0,
    "total": 0,
    "grade": "?"
  },
  "summary": {
    "blur_fail_count": 0,
    "blur_fail_pct": 0.0,
    "exposure_fail_count": 0,
    "exposure_fail_pct": 0.0,
    "avg_blur_score": 0.0,
    "avg_brightness": 0.0,
    "quality_notes": ""
  },
  "top_frames": [
    {
      "rank": 1,
      "path": "",
      "timestamp_s": 0,
      "blur_score": 0.0,
      "brightness": 0.0,
      "composite_score": 0.0,
      "thumbnail_ok": true,
      "thumbnail_notes": ""
    }
  ],
  "all_frames": [],
  "recommendations": {
    "critical": [],
    "recommended": [],
    "polish": []
  }
}
```

---

### Step 6 — Generate HTML report

```bash
.venv/bin/python3 storyboard/video-analysis/build_report.py \
  "assets/outputs/${STEM}-va-findings.json" \
  "assets/outputs/${STEM}-va-report.html"
```

---

### Step 7 — Deliver to student

Tell the student:
1. Score and grade
2. Best thumbnail path (rank 1 from top_frames)
3. Any critical quality issues
4. Report path: `assets/outputs/${STEM}-va-report.html`

Keep verbal summary to 5 sentences.

---

## Frame quality thresholds

| Metric | Poor | Acceptable | Good |
|--------|------|------------|------|
| Blur (Laplacian var.) | < 50 | 50–100 | > 100 |
| Brightness (mean lum.) | < 40 (under) or > 220 (over) | 40–80 / 180–220 | 80–180 |
| Composite score | < 0.4 | 0.4–0.65 | > 0.65 |

## Dependencies
```bash
bash setup.sh
# opencv-python and numpy required
```
