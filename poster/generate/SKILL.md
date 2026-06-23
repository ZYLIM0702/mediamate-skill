---
name: poster-generate
description: Use when the student asks to design / create / make a new poster for an event, campaign, or topic. Runs a 5-stage conversational workflow (Brief → Concept → Assets → Layout draft → Final render) that combines HTML/CSS/Playwright with free open-source assets (Unsplash photos, curated SVGs, Google Fonts, colorthief-derived palettes). No paid image-gen APIs.
---

# Poster Generation

A staged poster-design skill. The orchestrating LLM agent (you) drives the conversation; Python scripts in this folder are pure file-in / file-out helpers.

## Trigger phrases

- "make a poster for X"
- "design a poster about Y"
- "create a poster for [event]"
- "I need a poster for [topic]"

## Hard rules

1. **No one-shot prompting.** Walk all 5 stages, pausing for user confirmation between each.
2. **Read `REFERENCE.md` before writing any HTML.** It has platform dimensions, bleed, CSS recipes, font-loader snippets, and fallback asset sources.
3. **Script is silent.** Scripts never `input()`. You collect every choice in chat; pass to scripts via flags + JSON files.
4. **Writing rules.** All in-poster copy must pass the banned-word filter in top-level `CLAUDE.md` (no `delve / leverage / unlock / robust / seamless / em-dash appositive`). Active voice. Malaysian/SEA context where relevant.
5. **Design rules.** Follow the top `SKILL.md` design knowledge: 60-30-10 palette rule, max 2 font families, WCAG AA contrast (4.5:1 body / 3:1 large), respect the safe zones in `REFERENCE.md`.
6. **Minimum font sizes.** No user-facing text below **16px**. Labels ≥ 18px, subtitles ≥ 24px, titles ≥ 48px, hero text ≥ 72px. See `REFERENCE.md` for the full table. If content doesn't fit, cut content — never shrink text below minimums.

## 5-stage workflow

### Stage 1 — Brief

Ask the user, one question at a time:
1. Event / topic name?
2. Date + venue (if applicable)?
3. Audience?
4. Vibe (1–3 of: `playful, vibrant, elegant, editorial, bold, minimal, warm, cool, retro, futuristic, academic`)?
5. Tagline — ask:
   > "Do you want to **write a tagline** yourself, or should I **craft one** for you?"
   - If the user wants to write it, collect it now.
   - If the user wants it crafted: look at the event/topic name from Q1.
     - If the name clearly conveys the event's purpose (e.g. "UM Graduation Night 2026"), propose **2 tagline options** — one punchy/emotional, one descriptive — and ask the user to pick or tweak.
     - If the name is vague or could mean multiple things (e.g. "Zenith", "Orbit", "Project X"), ask one clarifying question first:
       > "Before I write a tagline — what is *[event name]* actually about? One sentence is enough."
       Then propose the 2 options and confirm.
   - Taglines must be 6–12 words, active voice, no banned words. Aim for something that creates atmosphere or anticipation, not just a description.
   - Store the confirmed tagline in `brief.json` under `"tagline": "<text or null>"`.
6. Must-include text/marks (logo, QR, hashtag, ...)?
   - **If the answer mentions a logo**, ask before moving to Q7:
     > "You mentioned a logo — will you **share the logo image** here, or should I **generate a styled badge** from the organisation name?"
   - If the user wants to provide the logo, handle it based on context:
     - *Claude Code*: ask the user to drop the file into `assets/samples/` and tell you the filename. Then proceed.
     - *Telegram / other chat bots*: the bot receives and saves the file attachment automatically. Never ask the user to touch any directory. Use the saved file path directly.
   - Store result in `brief.json` under `"logo": { "source": "provided"|"generated", "filename": "<name or null>" }`.
7. Language (`en` / `bm` / `mixed`)?
8. Platform (`ig-post` / `ig-story` / `fb-cover` / `x-header` / `print-a3`)?

Write the answers to `assets/outputs/posters/<slug>-<timestamp>/brief.json` matching the schema in `brief_schema.json`.

### Stage 2 — Concept

Propose **2–3 directions** as text. For each: palette idea, font-pair `id` from `fonts.json`, hero-image search query, decorative motif from `decorative.json`, and a layout archetype (e.g. "hero photo top 60%, title bottom-third, accent blob behind title").

Read `fonts.json` and `assets/decorative/decorative.json` before proposing — only reference items that exist there. If the decorative library is empty for the motif you want, fall back to the URL sources listed in REFERENCE.md.

User picks one direction.

### Stage 3 — Assets

**Logo prep (if `logo` is set in brief.json):**

- If `logo.source == "provided"`:
  1. Check for transparency (file is already saved to `assets/samples/<filename>`):
     ```bash
     .venv/bin/python3 -c "
     from PIL import Image
     img = Image.open('assets/samples/<filename>')
     print('ok' if img.mode == 'RGBA' and img.getextrema()[3][0] == 0 else 'needs-removal')
     "
     ```
  2. If output is `needs-removal`, strip the background:
     ```bash
     .venv/bin/python3 poster/generate/bg_remove.py \
         assets/samples/<filename> \
         --out assets/outputs/posters/<slug>-<ts>/_logos/logo.png
     ```
  3. Reference the logo in `poster.html` as `_logos/logo.png`.

- If `logo.source == "generated"`: create a CSS/SVG badge inline in `poster.html` using the organisation name.

Run, in order:

```bash
.venv/bin/python3 poster/generate/unsplash.py \
    --query "<your hero query>" --count 3 \
    --out assets/outputs/posters/<slug>-<ts>/_candidates/
```

Use the `Read` tool on each candidate jpg so the user sees thumbnails inline (Claude Code). On Telegram/Hermes, send the JPGs via `sendPhoto`. User replies `1`, `2`, or `3`.

Then extract the palette:

```bash
.venv/bin/python3 poster/generate/palette.py \
    assets/outputs/posters/<slug>-<ts>/_candidates/<N>.jpg \
    --out assets/outputs/posters/<slug>-<ts>/palette.json
```

Show the 5 swatches in chat. Confirm role assignments (or let the user override).

### Stage 4 — Layout draft

Write `assets/outputs/posters/<slug>-<ts>/poster.html` freestyle. **No template extension** — start from a blank file. Pull from REFERENCE.md for: `@page` CSS for the platform, Google Fonts loader URL, SVG noise/grain filter, glassmorphism / mesh-gradient / blob-clip recipes.

Render:
```bash
.venv/bin/python3 poster/generate/render.py \
    assets/outputs/posters/<slug>-<ts>/poster.html \
    --platform <platform> \
    --out assets/outputs/posters/<slug>-<ts>/poster.png
```

Show the PNG (via Read on Claude Code, sendPhoto on Telegram). Accept revisions; **edit `poster.html` in place**; re-render. Soft cap at 5 iterations — past that, propose returning to Stage 2 for a fresh concept.

After each edit, narrate the change in one sentence ("I darkened the accent to `#B8001F` and bumped the title to 96pt"). Do not paste full CSS diffs in chat unless asked.

### Stage 5 — Final render

Re-run render.py once more at full platform resolution. Print the final path. Done.

## File layout per run

```
assets/outputs/posters/<slug>-<timestamp>/
├── brief.json
├── _candidates/
│   ├── 1.jpg
│   ├── 2.jpg
│   ├── 3.jpg
│   └── _candidates.json
├── palette.json
├── poster.html
└── poster.png
```

Use `<slug>` = lowercased, hyphenated event name (e.g. `anugerah-belia-2026`). `<timestamp>` = `YYYYMMDD-HHMM`.

## What NOT to do

- Don't use >2 font families.
- Don't introduce colors outside the extracted palette without user OK.
- Don't skip bleed/safe-zone on `print-a3`.
- Don't auto-run the poster audit (`reporting/poster`) at the end — only when the user asks.
- Don't add a PDF output (out of scope for v1).
- Don't write banned words anywhere visible in the final poster.

## Setup

One-time:
1. `bash setup.sh` (installs colorthief, python-dotenv, playwright + chromium).
2. Create `.env` at repo root with `UNSPLASH_ACCESS_KEY=...` (free key at https://unsplash.com/developers).
   - **Prep this key in advance** — the workflow fails at Stage 3 (Assets) without it. Apply at https://unsplash.com/developers at least 10 minutes before starting.
3. Populate `assets/decorative/{blobs,waves,grain,doodles,frames}/` with CC0 SVGs and list them in `decorative.json` (one-time curation; ~30 assets is enough).

## Render quality

Screen platforms (`ig-post`, `ig-story`, `fb-cover`, `x-header`) render at **2x DPR** (e.g. IG Story = 2160x3840px) for crisp output on Retina/HiDPI displays. `print-a3` stays at 1x DPR since it already renders at 300dpi (3508x4961px). Do not lower DPR — the default 2x ensures text and fine details stay sharp.
