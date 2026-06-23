---
name: storyboard
description: Use for any storyboard or video pre/post-production task — script writing, HTML-to-video rendering (Hyperframes), video frame quality analysis, or background removal/greenscreen. Triggers on phrases like "write a script", "AV script", "shooting script", "hyperframes", "render a video from html", "check my video frames", "remove background", "greenscreen", "change background".
capabilities:
  - bash
  - read_file
  - write_file
  - vision
permissions:
  network: false
---

# Storyboard Pillar

Video pre-production and post-production pipeline. Six sub-skills — read the leaf `SKILL.md` for the task at hand.

## Sub-skills

| Sub-skill | Invoke when | SKILL.md |
|-----------|-------------|----------|
| **Script Writing** | Student wants an AV/shooting script from a brief | `storyboard/script-writing/SKILL.md` |
| **Hyperframes** | Student wants to render a video from HTML (installs HeyGen HyperFrames) | `storyboard/hyperframes/SKILL.md` |
| **Video Analysis** | Student wants frame quality scoring, blur detection, or thumbnail picking | `storyboard/video-analysis/SKILL.md` |
| **Greenscreen** | Student wants background removed or replaced (green screen or real scene) | `storyboard/greenscreen/SKILL.md` |

## Shared conventions

- All outputs go to `assets/outputs/`
- All scripts run via `.venv/bin/python3` (set up once with `bash setup.sh`)
- Every sub-skill ends with an HTML report — deliver the path, keep verbal summary to 5 sentences or fewer
- Never one-shot: always collect input in Step 1 before running any script

## Shot type reference (shared across sub-skills)

| Code | Name | When to use |
|------|------|-------------|
| ECU | Extreme Close-Up | Emotion, fine detail |
| CU | Close-Up | Face, reaction |
| MCU | Medium Close-Up | Interview standard |
| MS | Mid Shot | Waist up |
| MLS | Medium Long Shot | Full body + context |
| LS | Long Shot | Subject in environment |
| WS | Wide Shot | Establishing |
| OTS | Over the Shoulder | Conversation |
| POV | Point of View | First-person |
| B | B-Roll / Cutaway | Supporting visual |

## Platform aspect ratios (shared)

| Platform | Ratio | Safe zone |
|----------|-------|-----------|
| YouTube | 16:9 | 90% |
| IG Feed | 1:1 or 4:5 | 90% |
| IG Story / Reels | 9:16 | 80% vertical |
| TikTok | 9:16 | 80% vertical |
| Facebook | 1.91:1 | 90% |
| X (Twitter) | 16:9 | 90% |
