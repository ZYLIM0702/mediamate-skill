---
name: storyboard-greenscreen
description: Use when a student wants to remove or replace a background in an image or video frame. Triggers on phrases like "remove background", "change background", "greenscreen", "green screen", "replace background", "cut out subject", "SAM2 matting", "background swap". Handles both clean green screens (rembg) and real-world backgrounds (SAM2).
capabilities:
  - bash
  - read_file
  - write_file
  - vision
permissions:
  network: false
inputs:
  image:
    type: file
    description: Input image (PNG/JPG) — the shot with the background to remove
    required: true
  background:
    type: file_or_color
    description: New background image path, hex colour (#rrggbb), or "transparent"
    required: false
    default: transparent
  model:
    type: string
    description: "auto | rembg | sam2 — auto picks based on background type"
    required: false
    default: auto
  subject_hint:
    type: string
    description: Where the subject is — "centre", "left", "right", or pixel coords "x,y"
    required: false
    default: centre
---

# Greenscreen & Background Removal

Removes or replaces backgrounds using rembg (fast, clean backgrounds) or SAM2 (complex real-world backgrounds). Scores edge quality, halo presence, and composite naturalness.

## When to use
- Student shot on a green screen and wants the background replaced
- Student has a real-scene photo and wants the subject isolated
- Post-production compositing for a video or poster

## Inputs
| Input | How to provide | Required |
|-------|----------------|----------|
| Image | File path (PNG/JPG) | Yes |
| New background | Image path, hex colour, or `transparent` | No (default: transparent) |
| Model | `auto` / `rembg` / `sam2` | No (default: auto) |
| Subject hint | `centre`, `left`, `right`, or `x,y` coords | No (default: centre) |

## Outputs
- `assets/outputs/<stem>-cutout.png` — subject on transparent background (RGBA)
- `assets/outputs/<stem>-composite.jpg` — subject on new background (if provided)
- `assets/outputs/<stem>-gs-metrics.json` — edge quality metrics
- `assets/outputs/<stem>-gs-findings.json` — compiled findings
- `assets/outputs/<stem>-gs-report.html` — HTML report

---

## Workflow — follow every step in order

### Step 1 — Collect input

If image path is missing, ask: "Which image file should I process?"

Also ask:
- "What should the new background be? (image path, hex colour like #1a1a2e, or transparent)"
- "Is this a green screen shot or a real-world background?"

Set variables:
- `IMAGE` — input image path
- `STEM` — filename without extension
- `BG` — new background value
- `MODEL` — `auto`, `rembg`, or `sam2`
- `HINT` — subject position hint

**Model selection guide (auto logic):**
- Green / solid colour background → rembg (`u2net` or `u2net_human_seg`)
- Real-world / complex background, person subject → rembg `u2net_human_seg` first; if poor result, re-run with SAM2
- Fine detail (hair, fur, glass) → SAM2
- Non-person subject → rembg `u2net`

---

### Step 2 — Run background removal

```bash
.venv/bin/python3 storyboard/greenscreen/analyze.py "$IMAGE" \
  --model "$MODEL" \
  --subject-hint "$HINT" \
  --background "$BG" \
  --output-dir "assets/outputs" \
  --stem "$STEM" \
  --metrics "assets/outputs/${STEM}-gs-metrics.json"
```

Read the output metrics JSON. Note:
- `edge.mean_laplacian` — sharpness of the cutout edge (higher = cleaner)
- `edge.halo_detected` — true if bright fringe around subject
- `coverage.subject_pct` — percentage of frame the subject occupies
- `model_used` — which model was actually run

If SAM2 is not installed and the model is `sam2`, the script falls back to rembg and notes it in the metrics.

---

### Step 3 — View the cutout (you do this)

Read the output `${STEM}-cutout.png`. Examine it carefully:
- Is the subject cleanly isolated, or are there rough edges / missing parts?
- Is there a visible halo (bright fringe) around the subject?
- Are fine details (hair, fingers) preserved?

If the cutout is poor:
- For green screen: check if the original had green spill — note in findings
- For real-world: re-run with `--model sam2` if not already used

---

### Step 4 — Qualitative assessment (you do this)

#### 4a. Edge quality
- **Clean**: smooth, no jagged pixels, natural anti-aliasing
- **Rough**: jagged/stepped edges, especially on diagonal lines
- **Halo**: bright fringe around subject from background bleed

#### 4b. Subject coverage
- Is the full subject captured? (no missing limbs, no clipped head)
- Are any parts incorrectly removed (e.g. dark clothing removed along with dark background)?

#### 4c. Composite naturalness (if background provided)
- Does the lighting direction on the subject match the new background?
- Does the subject size feel natural in the scene?
- Are there obvious blending artefacts at the edges?

#### 4d. Score assignment

**Edge quality (0–25)**
- Clean edges, no visible jaggies: +15
- No halo detected: +10 (halo present: +0)

**Subject coverage (0–25)**
- Subject fully captured, no missing parts: +15
- No incorrect removal of subject areas: +10

**Matting detail (0–25)**
- Fine detail (hair, edges) preserved: +15
- Smooth alpha gradient at edges: +10

**Composite quality (0–25)** *(skip if output is transparent)*
- Lighting direction consistent: +10
- No edge artefacts in composite: +10
- Subject scale feels natural: +5

Total: 0–100. Grade: A≥85, B≥70, C≥55, D≥40, F<40

---

### Step 5 — Compile findings JSON

Create `assets/outputs/${STEM}-gs-findings.json`:

```json
{
  "metadata": {
    "title": "<filename>",
    "model_used": "rembg-u2net_human_seg",
    "background": "transparent",
    "analyzed_at": "<ISO datetime>"
  },
  "scores": {
    "edge_quality": 0,
    "subject_coverage": 0,
    "matting_detail": 0,
    "composite_quality": 0,
    "total": 0,
    "grade": "?"
  },
  "edge": {
    "mean_laplacian": 0.0,
    "halo_detected": false,
    "halo_regions_pct": 0.0,
    "edge_smoothness": "clean",
    "issues": []
  },
  "coverage": {
    "subject_pct": 0.0,
    "missing_parts": [],
    "incorrect_removal": []
  },
  "composite": {
    "has_composite": false,
    "lighting_match": true,
    "artefacts": [],
    "notes": ""
  },
  "output_paths": {
    "cutout": "assets/outputs/<stem>-cutout.png",
    "composite": "assets/outputs/<stem>-composite.jpg"
  },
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
.venv/bin/python3 storyboard/greenscreen/build_report.py \
  "assets/outputs/${STEM}-gs-findings.json" \
  "assets/outputs/${STEM}-gs-report.html" \
  "$IMAGE" \
  "assets/outputs/${STEM}-cutout.png"
```

---

### Step 7 — Deliver to student

Tell the student:
1. Score and grade
2. Cutout path: `assets/outputs/${STEM}-cutout.png`
3. Composite path (if applicable)
4. Any critical edge quality issues
5. Report: `assets/outputs/${STEM}-gs-report.html`

---

## Model decision guide

```
Background type?
├── Green / chroma key → rembg, model=u2net
├── Solid colour (not green) → rembg, model=u2net
├── Person on real background
│   ├── Simple background (plain wall, sky) → rembg, model=u2net_human_seg
│   └── Complex background (crowd, foliage) → SAM2
└── Non-person (product, logo) → rembg, model=u2net
Fine hair / transparent? → SAM2 always
```

## SAM2 install (one-time, if needed)
```bash
pip install git+https://github.com/facebookresearch/sam2.git --break-system-packages
# Download model checkpoint (small = faster):
# wget https://dl.fbaipublicfiles.com/segment_anything_2/sam2_hiera_small.pt
```

## Dependencies
```bash
bash setup.sh
# rembg already in requirements.txt
# SAM2: optional, see above
```
