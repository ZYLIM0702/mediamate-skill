---
name: utility
description: Use when the user needs general-purpose media helpers shared by every pillar — file format conversion, speech-to-text (SRT or Markdown), QR code generation/decoding, per-platform image resizing, or image cropping (CLI or local HTML UI). All scripts are Python; deps pinned in repo-root `requirements.txt`.
---

# Utility

Shared building blocks. Each leaf is one Python entry point; pillar skills (poster / reporting / storyboard) call into these.

## Leaves

| Leaf | Entry | Purpose |
|------|-------|---------|
| `file-conversion/` | `convert.py` | Docs (pandoc), images (Pillow), media (ffmpeg) |
| `speech-to-text/` | `transcribe.py` | Audio/video → `.srt` or `.md`, faster-whisper local |
| `qr/` | `generate.py`, `decode.py` | Make and read QR codes |
| `image-resize/` | `resize.py` | Resize to platform presets (IG, X, FB, LinkedIn, YT, TikTok) |
| `image-crop/` | `crop.py` | Vision-model-driven crop (`--box` filled by vision) + deterministic `--aspect` center crop |

## Install

```bash
# from repo root
python -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt
# system deps: ffmpeg, pandoc, zbar (brew install ffmpeg pandoc zbar)
```

## Conventions

- All scripts use `argparse`, expose `--help`.
- Inputs default to `assets/samples/`, outputs to `assets/outputs/`.
- Output filename pattern: `<stem>_<op><suffix>` (e.g. `talk_transcript.srt`, `poster_ig-square.png`).
- Scripts importable as modules (`from utility.qr.generate import make_qr`).
- Exit non-zero on failure; print human-readable error to stderr.

## Common workflow

```
input file → utility leaf script → assets/outputs/
                  ↑
       called by poster / reporting / storyboard pillars
```
