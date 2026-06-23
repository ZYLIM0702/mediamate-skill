---
name: storyboard-script-writing
description: Use when a student wants to write an AV script or shooting script from a brief. Triggers on phrases like "write a script", "AV script", "shooting script", "script from brief", "write me a script for my video". Outputs a two-column AV script as a Markdown file plus a clean HTML storyboard view. This is a generation skill — it writes the script, it does not grade it.
capabilities:
  - bash
  - read_file
  - write_file
permissions:
  network: false
inputs:
  brief:
    type: file_or_text
    description: Topic, brief, or description of the video (text file or pasted directly)
    required: true
  duration:
    type: string
    description: Target video duration (e.g. "30s", "2min", "5min")
    required: false
    default: "2min"
  platform:
    type: string
    description: "youtube | ig-reels | tiktok | fb | internal"
    required: false
    default: youtube
  tone:
    type: string
    description: "documentary | promotional | educational | narrative"
    required: false
    default: educational
  language:
    type: string
    description: "en | bm | mixed"
    required: false
    default: en
---

# Script Writing

Generates a structured two-column AV shooting script from a student's brief. You write the script following the rules below; the builder renders it as a clean HTML storyboard view (one card per shot) plus the AV table.

**No scoring.** You are generating the content, so there is nothing to grade — grading your own output is meaningless. The reporting/audit skills exist for student-submitted work; this skill just delivers a well-formed script the student can shoot from.

## When to use
- Student provides a topic and asks for a video script
- Student has a brief and wants it turned into a shot-by-shot shooting script
- Pre-production planning and shot listing

## Inputs
| Input | How to provide | Required |
|-------|----------------|----------|
| Brief / topic | File path or pasted text | Yes |
| Duration | e.g. `30s`, `2min`, `5min` | No (default: 2min) |
| Platform | `youtube` / `ig-reels` / `tiktok` / `fb` / `internal` | No (default: youtube) |
| Tone | `documentary` / `promotional` / `educational` / `narrative` | No (default: educational) |
| Language | `en` / `bm` / `mixed` | No (default: en) |

## Outputs
- `assets/outputs/<stem>-script.md` — two-column AV script (Markdown table)
- `assets/outputs/<stem>-script-report.html` — HTML storyboard view (open in browser)

---

## Workflow — follow every step in order

### Step 1 — Collect input

If any required input is missing, ask now:
- "What is the topic or brief for this video?"
- "How long should the video be?"
- "Which platform is this for?"
- "What tone — documentary, promotional, educational, or narrative?"

Set variables:
- `BRIEF` — brief text or file path
- `STEM` — kebab-case slug of the topic (e.g. `mental-health-awareness`)
- `DURATION` / `PLATFORM` / `TONE` / `LANG`

Save pasted brief to file if needed:
```bash
cat > assets/samples/${STEM}-brief.txt << 'EOF'
[pasted text here]
EOF
```

---

### Step 2 — Write the script (you do this)

Using the brief, write a full two-column AV shooting script. Build it from what you know of the brief, platform, tone, and the shot-type / pacing references below — this is the actual deliverable, so make it specific and shootable.

**Rules:**
- Scene numbers padded to two digits: `01`, `02`, etc.
- Shot type codes from the pillar SKILL.md (ECU / CU / MCU / MS / MLS / LS / WS / OTS / POV / B)
- Duration per shot: 2–8s for fast platforms (Reels, TikTok), 4–15s for YouTube/documentary
- Target shot count: 30s ≈ 6–8 shots, 1min ≈ 12–16, 2min ≈ 20–30, 5min ≈ 40–60
- Every shot has: VIDEO description, AUDIO cue (VO/dialogue/SFX/music), DURATION
- At least one B-roll shot per two talking-head shots
- Open with a strong establishing shot (WS or LS); close with a clear CTA or sign-off
- Be specific: locations (EXT/INT), camera movement (STATIC / PAN / TILT / DOLLY / HANDHELD), subject position
- Use ≥3 distinct audio types (VO / DIALOGUE / SFX / MUSIC) across the script
- No banned words (delve, leverage, unlock, robust, seamless, em-dash appositive)

**Pacing reference:**

| Platform | Avg shot duration | Shots per minute |
|----------|-------------------|------------------|
| TikTok / Reels | 2–4s | 15–30/min |
| YouTube (educational) | 5–10s | 6–12/min |
| Documentary | 6–15s | 4–10/min |
| Promotional | 3–6s | 10–20/min |

**Script Markdown format — save to `assets/outputs/${STEM}-script.md`:**

```markdown
# [TITLE]

**Duration:** [TARGET] | **Platform:** [PLATFORM] | **Tone:** [TONE] | **Language:** [LANG]

| # | SHOT | VIDEO | AUDIO | DUR |
|---|------|-------|-------|-----|
| 01 | WS | EXT. LOCATION — Wide establishing shot. Camera STATIC. | MUSIC: Soft intro fade in. | 4s |
| 02 | MCU | INT. Subject faces camera. Slight lead room right. | VO: "Opening line here." | 6s |
| 03 | B | INSERT — close-up of relevant detail. | SFX: Ambient sound. MUSIC: continues. | 3s |
```

Keep the header line (`# title`), the meta line (`**Duration:** … | …`), and the table columns exactly in this order — the builder parses them to draw the storyboard cards.

---

### Step 3 — Generate the HTML storyboard view

```bash
.venv/bin/python3 storyboard/script-writing/build_report.py \
  "assets/outputs/${STEM}-script.md" \
  "assets/outputs/${STEM}-script-report.html"
```

The builder parses your markdown and renders: a header with the meta chips, a storyboard grid (one card per shot showing shot #, type, duration, video, audio), the full AV table, and a collapsible raw-markdown view. No scores.

---

### Step 4 — Deliver to student

1. `open` the HTML report so it shows on screen.
2. Give both paths: script `.md` and the HTML view.
3. One or two lines on the creative choices you made (structure, pacing for the platform) — not a grade.

Keep the verbal summary to 4 sentences or fewer.

---

## Dependencies
```bash
bash setup.sh
```
