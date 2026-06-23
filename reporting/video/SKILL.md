---
name: video-audit
description: Use when a student wants to audit, grade, or get feedback on a video they produced. Triggers on phrases like "check my video", "audit my video", "grade my video", "give feedback on my video", or "run video audit on [file]". Outputs a structured HTML report with scores for technical quality, audio/speech, pacing/editing, and storytelling.
capabilities:
  - bash
  - read_file
  - write_file
permissions:
  network: false
inputs:
  video:
    type: file
    description: Finished video file (MP4, MOV, MKV, or similar)
    required: true
  platform:
    type: string
    description: "youtube | ig-reels | tiktok | fb"
    required: false
    default: youtube
---

# Video Audit Report

Audits a student-produced video across four dimensions: technical quality, audio & speech, pacing & editing, and storytelling & composition. Output is a self-contained HTML report saved to `assets/outputs/`.

## When to use
- Student submits a video and asks for feedback or a grade
- Pre-submission check before uploading to YouTube/Instagram/TikTok
- Peer review workflow for video production assignments

## Inputs
| Input | How to provide | Required |
|---|---|---|
| Video file | File path (MP4/MOV/MKV) | Yes |
| Platform | `youtube` / `ig-reels` / `tiktok` / `fb` | No (default: youtube) |

## Output
- `assets/outputs/<stem>-video-audit-report.html` — full HTML report (open in browser)
- `assets/outputs/<stem>-metrics.json` — raw quantitative metrics from analyze.py
- `assets/outputs/<stem>-findings.json` — compiled findings (input to HTML builder)
- `/tmp/video-toolkit-<stem>/` — frames, transcript, Gemini audio analysis, music JSON

---

## Workflow — follow every step in order

### Step 1 — Collect input

Set variables:
```
VIDEO   = path to video file (e.g. assets/samples/student-video.mp4)
STEM    = filename without extension (e.g. student-video)
PLATFORM = youtube | ig-reels | tiktok | fb
OUT_DIR  = assets/outputs
TMP_DIR  = /tmp/video-toolkit-${STEM}
```

Create working directory:
```bash
mkdir -p "$TMP_DIR" "$OUT_DIR"
```

---

### Step 2 — Extract frames + audio (video-toolkit)

**Frame extraction** — use interval mode for most videos:
```bash
~/.claude/skills/video-toolkit/.venv/bin/python3 \
  ~/.claude/skills/video-toolkit/scripts/extract_frames.py \
  "$VIDEO" 3 "$TMP_DIR/frames"
```

Choose interval based on video type:
| Type | Interval |
|---|---|
| Talking head / interview | 3s |
| Action / fast-cut | 1s |
| Documentary / B-roll heavy | 2s |
| Tutorial / screen recording | 2s |

After extraction, check frame count. If fewer than 5 frames for a 1-min video, re-run with shorter interval.

**Audio extraction:**
```bash
~/.claude/skills/video-toolkit/.venv/bin/python3 \
  ~/.claude/skills/video-toolkit/scripts/extract_audio.py \
  "$VIDEO" "$TMP_DIR/audio.wav"
```

---

### Step 3 — Transcribe + audio analysis (video-toolkit)

**Speech transcription (Whisper):**
```bash
~/.claude/skills/video-toolkit/.venv/bin/python3 \
  ~/.claude/skills/video-toolkit/scripts/transcribe_audio.py \
  "$TMP_DIR/audio.wav" base > "$TMP_DIR/transcript.md"
```

**Audio understanding (Gemini) — requires Gemini API key:**
```bash
~/.claude/skills/video-toolkit/.venv/bin/python3 \
  ~/.claude/skills/video-toolkit/scripts/analyze_audio_gemini.py \
  "$TMP_DIR/audio.wav" "$TMP_DIR/gemini_audio.md"
```

This writes `$TMP_DIR/gemini_audio.json` automatically. Check `has_music` field.

**Music identification (Shazam) — only if Gemini detected music:**
```bash
~/.claude/skills/video-toolkit/.venv/bin/python3 \
  ~/.claude/skills/video-toolkit/scripts/identify_music.py \
  "$TMP_DIR/audio.wav" "$TMP_DIR/gemini_audio.json" "$TMP_DIR/music.md"
```

If Gemini API key is not configured, skip steps 3b and 3c. Note `audio.gemini_error` in findings and assess audio from the Whisper transcript only.

---

### Step 4 — Run quantitative analyzer

```bash
.venv/bin/python3 reporting/video/analyze.py "$VIDEO" \
  --frames-dir "$TMP_DIR/frames" \
  --transcript "$TMP_DIR/transcript.md" \
  --platform "$PLATFORM" \
  --output "$OUT_DIR/${STEM}-metrics.json"
```

Read the output JSON. Note:
- `probe.width`, `probe.height`, `probe.fps`, `probe.bitrate_kbps` — technical specs
- `loudness.integrated_lufs` — compare to platform target (-14 LUFS YouTube, -16 LUFS Facebook)
- `cuts.cuts_per_min` — compare to platform benchmark range
- `frames[*].blur_flag` — any blurry frames?
- `frames[*].overexposed` / `underexposed` — exposure issues?
- `shake.shake_flag` — camera stability
- `transcript.wpm` — speaking rate (target 120–180 wpm for journalism)
- `transcript.filler_per_min` — filler word density (>5/min is notable)
- `platform_check.*_ok` — all compliance flags

If dependencies missing, run `bash setup.sh` from the repo root. ffmpeg is a system dep: `brew install ffmpeg`.

---

### Step 5 — View keyframes (you do this)

Read the frame image files directly from `$TMP_DIR/frames/`. You can view images. Examine at least 6 frames spread across the video — look at beginning, middle, and end.

---

### Step 6 — Qualitative analysis (you do this)

Using the keyframes + metrics JSON + Gemini/Whisper outputs, assess the following. Be specific and direct.

#### 6a. Hook strength (first 0–15 seconds)
Read the transcript excerpt and look at the first 1–2 frames.
- Does the video open with a strong visual or statement that grabs attention?
- Is the subject/topic established within the first 10 seconds?
- Is there an immediate reason to keep watching?

Set `storytelling.hook_ok: true/false` and write `storytelling.hook_notes`.

#### 6b. Body / development
- Is there a clear logical or narrative progression?
- Do B-roll shots support or contradict what is being said?
- Are transitions appropriate and consistent?

Write `storytelling.body_notes`.

#### 6c. Outro / CTA
- Does the video end with a clear statement, question, or call-to-action?
- Or does it trail off or cut abruptly?

Set `storytelling.cta_present: true/false` and write `storytelling.outro_notes`.

#### 6d. Composition
For each keyframe, note:
- Is the subject well-framed? (rule of thirds, headroom, lead room)
- Is background clutter distracting?
- Is lighting flat, harsh, or well-balanced?

Summarize in `storytelling.composition_notes` (2–4 sentences).

#### 6e. B-roll and visual variety
- Count how many distinct shot types appear (wide, medium, close-up, cutaway)
- Is the video talking-head only, or does it use visual variety?

Write `storytelling.b_roll_notes`.

#### 6f. Pacing assessment
Compare `cuts.cuts_per_min` to platform benchmark from `platform_check`:
- Below low: slow-paced, may feel static
- Within range: appropriate
- Above high: frenetic, may be disorienting

Set `pacing.pacing_assessment` to `"Too slow"`, `"On target"`, or `"Too fast"`.

#### 6g. Score assignment
Score each dimension out of 25:

**Technical (0–25)**
- Resolution meets platform minimum: +8
- Bitrate meets platform minimum: +6
- FPS is standard (24/25/30/60): +4
- No blurry frames (or <20% blurry): +4 (>50% blurry: +0)
- Camera stable (shake_flag false): +3

**Audio & Speech (0–25)**
- Loudness within ±3 LUFS of target: +8 (>±6: +0)
- Speaking rate 120–180 wpm: +6 (outside 100–200: +0)
- Filler words <3/min: +6 (3–6/min: +3, >6/min: +0)
- No music copyright issues (or music identified and licensed): +5

**Pacing & Editing (0–25)**
- CPM within platform benchmark: +10 (±20% outside: +5, >40% outside: +0)
- No jump cuts without purpose: +7
- Transitions consistent: +5
- Clear structure (acts/beats): +3

**Storytelling (0–25)**
- Strong hook (grabs attention within 10s): +8
- Clear narrative arc (beginning → middle → end): +8
- CTA or closing statement present: +5
- Visual composition (rule of thirds, framing, lighting): +4

Total: 0–100
Grade: A≥85, B≥70, C≥55, D≥40, F<40

---

### Step 7 — Compile findings JSON

Create `assets/outputs/${STEM}-findings.json` with this exact schema:

```json
{
  "metadata": {
    "title": "<filename or video title>",
    "platform": "<platform label>",
    "duration_hms": "00:00:00",
    "resolution": "1920×1080",
    "video_codec": "h264",
    "analyzed_at": "<ISO datetime>"
  },
  "scores": {
    "technical": 0,
    "audio_speech": 0,
    "pacing_edit": 0,
    "storytelling": 0,
    "total": 0,
    "grade": "?"
  },
  "technical": {
    "resolution": "1920×1080",
    "fps": 0,
    "bitrate_kbps": 0,
    "size_mb": 0,
    "video_codec": "h264",
    "audio_codec": "aac",
    "checks": [
      {"check": "Resolution", "value": "1920×1080", "ok": true, "note": ""}
    ]
  },
  "audio": {
    "integrated_lufs": -14.0,
    "true_peak_dbtp": -1.0,
    "loudness_range_lu": 6.0,
    "lufs_ok": true,
    "lufs_note": ""
  },
  "speech": {
    "wpm": 0,
    "filler_count": 0,
    "filler_per_min": 0.0,
    "filler_examples": [],
    "word_count": 0,
    "lufs_note": "",
    "excerpt": ""
  },
  "music": [],
  "frames": [],
  "shake": {"avg_flow": 0.0, "shake_flag": false},
  "pacing": {
    "cut_count": 0,
    "cuts_per_min": 0.0,
    "cpm_benchmark": "8–30 cpm",
    "cpm_low": 8,
    "cpm_high": 30,
    "pacing_assessment": "On target",
    "pacing_notes": ""
  },
  "platform": {
    "platform": "YouTube",
    "platform_key": "youtube",
    "resolution_ok": true,
    "resolution_flag": "",
    "fps_ok": true,
    "fps_flag": "",
    "ar_match": true,
    "bitrate_ok": true,
    "bitrate_flag": "",
    "duration_ok": true,
    "duration_flag": "",
    "lufs_target": -14
  },
  "storytelling": {
    "hook_ok": true,
    "hook_notes": "",
    "body_notes": "",
    "cta_present": true,
    "outro_notes": "",
    "composition_notes": "",
    "b_roll_notes": ""
  },
  "recommendations": {
    "critical": [
      {"title": "...", "detail": "..."}
    ],
    "recommended": [
      {"title": "...", "detail": "..."}
    ],
    "polish": [
      {"title": "...", "detail": "..."}
    ]
  }
}
```

Populate from:
- `metrics.json` → fill `technical`, `audio`, `speech` (wpm/filler/excerpt), `frames`, `shake`, `pacing.cut_count/cuts_per_min`, `platform`
- `music.md` or music JSON → fill `music[]` array (title, artist, album, year, timestamp)
- Your qualitative analysis → fill `storytelling`, `pacing.pacing_assessment`, `scores`, `recommendations`

Pacing benchmark values come from `platform_check.cuts_per_min_low/high` in metrics.json.

Recommendations must be specific and actionable:
- Critical: "Integrated loudness is -22 LUFS, 8 dB below the YouTube target of -14 LUFS — re-export with loudness normalization enabled."
- Not: "Fix the audio levels."

---

### Step 8 — Generate HTML report

```bash
.venv/bin/python3 reporting/video/build_report.py \
  "assets/outputs/${STEM}-findings.json" \
  "assets/outputs/${STEM}-video-audit-report.html" \
  "$TMP_DIR/frames"
```

The third argument embeds up to 6 keyframe thumbnails in the report. Open the `.html` file in any browser.

---

### Step 9 — Deliver to student

Tell the student:
1. Overall score and grade
2. Top 3 critical issues (from recommendations.critical)
3. Path to the report: `assets/outputs/${STEM}-video-audit-report.html` — open in browser

Keep the verbal summary to 5 sentences or fewer — the HTML report has the full detail.

---

## Scoring quick-reference

| Score | Grade | Meaning |
|---|---|---|
| 85–100 | A | Submission-ready, minor polish only |
| 70–84  | B | Solid production, specific fixes needed |
| 55–69  | C | Audio or pacing gaps — revise before submission |
| 40–54  | D | Multiple dimension failures |
| 0–39   | F | Foundational problems — reshoot/re-edit recommended |

## Platform specs quick-reference

| Platform | Resolution | Aspect | Max duration | LUFS target | CPM benchmark |
|---|---|---|---|---|---|
| youtube | 1920×1080 min | 16:9 | None | -14 | 8–30 |
| ig-reels | 1080×1920 min | 9:16 | 90s | -14 | 20–60 |
| tiktok | 1080×1920 min | 9:16 | 10min | -14 | 20–60 |
| fb | 1920×1080 min | 16:9 | 4h | -16 | 8–30 |

## Speaking rate benchmarks

| Rate | Assessment |
|---|---|
| <100 wpm | Very slow — may feel lethargic |
| 100–120 wpm | Slow — deliberate style |
| 120–180 wpm | Target range for news/documentary |
| 180–220 wpm | Fast — needs clear enunciation |
| >220 wpm | Very fast — likely hard to follow |

## Dependencies

**Repo venv** (covers opencv-python, Jinja2, Pillow, and all other skill deps):
```bash
bash setup.sh
```

**System dep** — ffmpeg:
```bash
brew install ffmpeg
```

**video-toolkit** (separate venv, for Whisper/Gemini/Shazam — `setup.sh` will print instructions):
```bash
bash ~/.claude/skills/video-toolkit/scripts/install_dependencies.sh
~/.claude/skills/video-toolkit/.venv/bin/python3 \
  ~/.claude/skills/video-toolkit/scripts/setup_api_keys.py gemini YOUR_GEMINI_KEY
```

Get Gemini key: https://aistudio.google.com/app/apikey
