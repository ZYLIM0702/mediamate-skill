---
name: file-conversion
description: Use when converting between file formats — documents (md/docx/pdf/html via pandoc), images (png/jpg/webp/tiff via Pillow), or audio/video (mp4/mov/wav/mp3 via ffmpeg). Single CLI dispatches to the right backend based on input/output extension.
---

# File Conversion

## When to use
- "convert this markdown to pdf"
- "turn this docx into html"
- "save these jpgs as webp"
- "extract audio from mp4 as wav"

## CLI

```bash
python convert.py input.<ext> output.<ext> [--quality N] [--dpi N]
```

Backend chosen by extension pair.

| Input → Output | Backend |
|----------------|---------|
| md / docx / html / pdf / rtf / tex / epub | `pandoc` |
| png / jpg / webp / tiff / bmp / gif | `Pillow` |
| mp4 / mov / mkv / wav / mp3 / m4a / webm | `ffmpeg` |

## System deps
- `pandoc` — `brew install pandoc`
- `ffmpeg` — `brew install ffmpeg`
- `Pillow` — from `requirements.txt`

## Examples
```bash
python convert.py report.md report.pdf
python convert.py photo.jpg photo.webp --quality 85
python convert.py talk.mp4 talk.wav
```

## Common mistakes
- Forgetting system deps installed
- PDF from markdown without LaTeX engine — install `mactex` or use `--pdf-engine=weasyprint`
