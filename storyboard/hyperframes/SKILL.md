---
name: storyboard-hyperframes
description: Use when a student wants to GENERATE a video from HTML/CSS — motion graphics, animated lower-thirds, kinetic typography, data-viz clips, or a full rendered MP4 for a pitch or social post. Triggers on phrases like "hyperframes", "render a video from html", "make a motion graphic", "animated title card", "html to video", "generate an MP4". This skill does not render video itself — it installs HeyGen HyperFrames and hands off to it.
capabilities:
  - bash
permissions:
  network: true
---

# Hyperframes (HeyGen) — install + hand-off

This skill is a pointer, not a renderer. The real tool is **HyperFrames** by HeyGen: an open-source framework that turns HTML/CSS + seekable animations into deterministic MP4 video (headless Chrome seeks each frame, FFmpeg encodes). It is built for AI agents that already write HTML.

Do **not** reimplement video rendering here. Install HyperFrames and let it drive the work.

## When to use
- Student wants a rendered video clip from code (titles, motion graphics, kinetic type, animated charts)
- Student wants an MP4 for a pitch deck, reel, or social post built from HTML
- Any "html to video" / "render an MP4" request

> For auditing footage the student already shot (frame quality, blur, thumbnail picking), use `storyboard/video-analysis/SKILL.md` instead — that is a separate, local tool.

## Install (run once)

HyperFrames ships as an agent skill. Install it into the agent's skill set:

```bash
GIT_LFS_SKIP_SMUDGE=1 npx skills add heygen-com/hyperframes
```

`GIT_LFS_SKIP_SMUDGE=1` matters — the repo carries ~240MB of MP4 test baselines via Git LFS, and the install can hang pulling them without it.

Requirements:
- **Node.js 22+**
- **FFmpeg** on `PATH` (encodes captured frames to MP4)

CLI alternative (project-local, no agent skill):

```bash
npx hyperframes init my-video    # scaffold
npx hyperframes preview          # live preview
npx hyperframes render           # render to MP4
```

A `pip install hyperframes` package also exists (still needs FFmpeg on `PATH`).

## After install

Once the HyperFrames skill is installed, follow **its** SKILL.md / docs for authoring and rendering — it owns the compositions, preview, and render steps. This skill's job ends at install + hand-off.

## Reference
- Repo: https://github.com/heygen-com/hyperframes
- Docs: https://hyperframes.heygen.com/
