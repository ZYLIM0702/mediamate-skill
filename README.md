# MediaMate for OpenClaw

<img width="1672" height="941" alt="ChatGPT Image Jun 23, 2026, 10_02_21 PM" src="https://github.com/user-attachments/assets/cb76806f-e9b2-4bde-ad45-aa9ffe7d399d" />

MediaMate is a Media & Communications capability stack for OpenClaw, built for UM Bachelor of Media Studies coursework. Skills are organized as a four-pillar tree following the Claude Code `SKILL.md` convention. Each directory has a `SKILL.md` that describes when to use it and what it does.

## Structure

```
media-comm-skills/
├── SKILL.md                # Top-level knowledge: design rules, MCP setup
├── poster/                 # Pillar 1 — Poster generation (staged, no one-shot)
│   └── generate/
├── reporting/              # Pillar 2 — Audit reports from student work
│   ├── trend/
│   ├── news-quality/
│   ├── video/
│   └── poster/             # Poster audit lives here, not under poster/
├── storyboard/             # Pillar 3 — Script → video pipeline
│   ├── script-writing/
│   ├── hyperframes/        # Installs HeyGen HyperFrames (HTML → MP4)
│   ├── video-analysis/
│   └── greenscreen/
├── utility/                # Pillar 4 — Shared helpers (Python)
│   ├── file-conversion/    # pandoc / Pillow / ffmpeg dispatcher
│   ├── speech-to-text/     # faster-whisper → .srt or .md
│   ├── qr/                 # generate (color + logo) and decode
│   ├── image-resize/       # platform presets (IG / X / FB / LinkedIn / YT / TikTok)
│   └── image-crop/         # Vision-model-driven crop: user describes region → model views image → --box; also --aspect for geometric center crop
├── requirements.txt        # Python deps for the utility pillar
└── assets/
    ├── samples/            # Inputs
    └── outputs/            # Generated artifacts
```

## Four pillars

| Pillar | What it does |
|--------|--------------|
| **Poster** | Generate posters through staged steps (brief → palette → assets → render). No one-shot prompting. Poster *auditing* is a reporting skill (`reporting/poster/`). |
| **Reporting** | Build PDF reports from multiple news / video / poster sources. Four report types: trend, student-written news quality, video, poster. |
| **Storyboard** | Script writing → Hyperframes video (HeyGen HTML→MP4) → analysis → greenscreen / background replacement. |
| **Utility** | Python helpers used by every pillar: file conversion (pandoc/Pillow/ffmpeg), speech-to-text (faster-whisper → SRT or MD), QR generate (color + logo) and decode, platform image resize (IG/X/FB/LinkedIn/YT/TikTok), and vision-model-driven image crop (user describes the region in chat). |

## Install (utility pillar)

```bash
python -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt
# system deps (macOS)
brew install ffmpeg pandoc zbar
```

## Utility quick-start

```bash
# file conversion
python utility/file-conversion/convert.py report.md report.pdf
python utility/file-conversion/convert.py photo.jpg photo.webp --quality 85

# speech-to-text
python utility/speech-to-text/transcribe.py talk.mp4 --format srt
python utility/speech-to-text/transcribe.py talk.mp4 --format md --timestamps

# QR
python utility/qr/generate.py "https://um.edu.my" --fg "#1a1a1a" --bg "#fff7e6" --logo logo.png --ec H
python utility/qr/decode.py poster.png

# image resize (single or batch)
python utility/image-resize/resize.py poster.png --preset ig-square,ig-story,linkedin-post

# image crop — vision-model-driven
# user: "crop just the title block of this poster"
# assistant (vision model) views poster.png, computes pixel box, then:
python utility/image-crop/crop.py poster.png --box 60,40,1000,260 --output title.png
# geometric center crop (no vision needed):
python utility/image-crop/crop.py poster.png --aspect 16:9
```

## How to work in this repo

1. Read top-level `SKILL.md` first — design rules, banned words, MCP setup live there.
2. Open the pillar `SKILL.md` for the task type you are tackling.
3. Open the leaf `SKILL.md` for the specific subtask.
4. Drop inputs in `assets/samples/`, produced artifacts in `assets/outputs/`.

## Tooling and MCPs

When the user is working on a specific stack, install the matching MCP server.

- **Photoshop** — raster editing, retouch
- **Blender** — 3D modeling, render
- **Unity** — interactive / AR / game
- **Figma** — UI and poster layout

## Writing conventions

All user-facing text (reports, captions, ad copy, scripts) must pass the banned-word filter defined in the user's global `CLAUDE.md` — no "delve / leverage / unlock / robust / seamless / em-dash appositive / …". Code, identifiers, and commit messages are exempt.

## Prerequisites — API keys

Some skills require external API keys. Set them up before using the relevant pillar.

| Key | Skill | How to get it | Where to set it |
|-----|-------|---------------|-----------------|
| `UNSPLASH_ACCESS_KEY` | Poster → hero photo search (`unsplash.py`) | [Unsplash Developers](https://unsplash.com/developers) — free tier, 50 req/hr | `.env` at repo root, or export as env var |

Create a `.env` file at the repo root:
```
UNSPLASH_ACCESS_KEY=your_key_here
```

Or export it inline:
```bash
export UNSPLASH_ACCESS_KEY=your_key_here
```

> ⚠️ **Prep this key in advance** — the poster generation workflow will fail at Stage 3 (Assets) without it. Apply for the free Unsplash developer key at least 10 minutes before you start, as approval may not be instant.

## Status

Reporting pillar (trend, news quality, video, poster) and utility pillar are functional. Some leaf `SKILL.md` files remain scaffolding for teammates to fill in.
