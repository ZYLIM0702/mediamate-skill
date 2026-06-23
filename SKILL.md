---
name: mediamate
description: Use when working on UM Bachelor of Media Studies coursework — poster audit/generation, multi-source reporting (trend, news quality, video, poster reports), storyboard pipelines (script, Hyperframes HTML-to-video, video analysis, greenscreen), or media utilities (file conversion, speech-to-text, QR gen/decode, platform image resize, image crop). Loads design rules, project conventions, and required MCP integrations (Photoshop, Blender, Unity, Figma).
---

# MediaMate for OpenClaw

Top-level knowledge base for MediaMate, the four-pillar Media & Communications capability stack for OpenClaw. Pillar and leaf `SKILL.md` files extend this with task-specific workflows.

## Pillars

| Pillar | Path | Purpose |
|--------|------|---------|
| Poster | `poster/` | Generate posters in staged steps (no one-shot prompting); auditing is under `reporting/poster/` |
| Reporting | `reporting/` | PDF reports from multiple sources (trend / news / video / poster) |
| Storyboard | `storyboard/` | Script → storyboard → video pipeline |
| Utility | `utility/` | File conversion, STT (srt/md), QR gen+decode, platform image resize, vision-driven image crop |

## Design Knowledge (poster + visual)

Distilled from media-comm textbooks. Web search to fill gaps when unsure.

### Arrangement rules
- Grid / column system (rule of thirds, 12-col, golden ratio)
- Visual hierarchy: focal point → secondary → supporting
- Alignment: left / center / optical — pick one per axis, do not mix
- Proximity: group related, separate unrelated; whitespace is a tool not waste
- Balance: symmetric vs asymmetric, weight distribution
- Repetition and rhythm for cohesion

### Typography
- Type pairing: max 2 families (display + body)
- Hierarchy by size, weight, case — not by color alone
- Line length 45–75 chars body, leading ~1.4×
- Contrast WCAG AA min (4.5:1 body, 3:1 large)

### Color
- Palette size 3–5 (primary, secondary, accent, neutral, optional warning)
- Color theory: complementary / analogous / triadic / split-complementary
- 60-30-10 distribution rule
- Brand and cultural meaning checks

### Composition checks (used by `reporting/poster`)
- Bleed / safe zone respected
- Resolution adequate for print (300 dpi) or screen
- Background removal clean (no halos)
- Logo / mandatory marks present

## Tooling

When the user works on a stack, install the matching MCP server (Photoshop for raster edit/retouch, Blender for 3D modeling/render, Unity for interactive/game/AR, Figma for UI/poster layout).

## Anti-AI-tell writing rules

All written deliverables (reports, captions, ad copy) must pass the banned-word filter in user's global `CLAUDE.md`. No "delve, leverage, unlock, robust, seamless, em-dash appositive, …".

## Output Delivery Rules

When a skill produces a final deliverable, the agent must **show it to the user**, not just print a file path.

### What to open for the user (always)
- **HTML reports** → `open` in browser so the user sees it immediately
- **PDF reports** → `open` in browser / Preview
- **Images** (PNG, JPG, WebP) → attach via `MEDIA:` directive in the reply
- **Videos** (MP4, etc.) → attach via `MEDIA:` directive
- **Audio** (MP3, WAV) → attach via `MEDIA:` directive

### What to just copy to Desktop + reference
- **JSON / CSV / raw data files** → copy to `~/Desktop/` for easy access, mention the path
- **Source code / scripts** → mention the path, offer to open in editor

### Delivery flow for every output
1. **Open** the deliverable with `open <path>` so it appears on screen.
2. **Attach** images/video/audio inline with `MEDIA:<path>` in your reply.
3. **Copy** to `~/Desktop/` if it's a file the user might want to share or submit.
4. **Never** end a task with just a file path — always `open` or `MEDIA:` so the user sees the result.

### Channel fallbacks
- If `message` tool can't attach files to the current channel (e.g. webchat), fall back to `open` + `MEDIA:`.
- If Canvas is available (paired node), use `canvas present` to embed HTML inline.
- If nothing works, `open` the file and copy to Desktop — at minimum the user sees it.

## How to use this repo

1. Read this top `SKILL.md` for shared knowledge.
2. Open the pillar `SKILL.md` for the task at hand.
3. Open the leaf `SKILL.md` for the specific subtask.
4. Drop inputs in `assets/samples/`, outputs in `assets/outputs/`.

## Reporting routing

When a student asks to audit, grade, or review their own media work, route to the matching reporting skill in this repo — always use these skills, do not improvise an ad-hoc review:

| Request | Skill |
|---|---|
| Audit / grade / review a **video** they produced ("check my video", "video analysis", "grade my video") | `reporting/video/SKILL.md` |
| Audit / grade / review a **news article** they wrote | `reporting/news-quality/SKILL.md` |
| **Trend** analysis / PR brief on a topic | `reporting/trend/SKILL.md` |
| Audit / grade / review a **poster** they designed | `reporting/poster/SKILL.md` |
