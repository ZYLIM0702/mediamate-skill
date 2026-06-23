---
name: speech-to-text
description: Use when transcribing audio or video to text. Outputs SRT (timed subtitles) or Markdown (plain transcript with optional speaker/timestamp headers). Backend is faster-whisper running locally — no API key needed. Supports any audio/video format ffmpeg can read.
---

# Speech to Text

## When to use
- Lecture / interview transcript
- Subtitle file (.srt) for a video
- Convert podcast to readable Markdown

## CLI

```bash
python transcribe.py input.<mp3|mp4|wav|...> --format srt
python transcribe.py input.mp4 --format md --model small
```

## Flags
| Flag | Default | Notes |
|------|---------|-------|
| `--format` | `srt` | `srt` or `md` |
| `--model` | `base` | `tiny`, `base`, `small`, `medium`, `large-v3` |
| `--language` | auto | ISO code, e.g. `en`, `zh`, `ms` |
| `--output` | derived | Path; default `<stem>.<format>` next to input |
| `--timestamps` | off (md only) | Insert `[hh:mm:ss]` headers in MD |

## Backend
`faster-whisper` (CTranslate2). First run downloads model into `~/.cache`.

## System deps
- `ffmpeg` for non-wav inputs

## Output examples

**SRT**
```
1
00:00:00,000 --> 00:00:03,200
Hello and welcome to the show.
```

**Markdown (with --timestamps)**
```
[00:00:00] Hello and welcome to the show.
[00:00:03] Today we cover ...
```
