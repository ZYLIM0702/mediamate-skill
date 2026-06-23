# REFERENCE — read before writing any poster HTML

This file is the LLM's per-run cheat sheet. It exists because the generate pillar deliberately has **no shared `base.html.jinja`** — every poster's HTML is freestyle. Copy whatever you need from here into the poster file.

## Platform dimensions (must match `render.py`)

| Platform | Pixel size | Aspect | Notes |
|---|---|---|---|
| `ig-post` | 1080×1080 | 1:1 | Instagram feed |
| `ig-story` | 1080×1920 | 9:16 | IG Story / Reels cover |
| `fb-cover` | 1640×624 | ~2.6:1 | Facebook page cover |
| `x-header` | 1500×500 | 3:1 | X (Twitter) header |
| `print-a3` | 3508×4961 | √2:1 | A3 portrait @ 300dpi |

Set the body to the *exact* pixel dimensions of the target — `render.py` sets the viewport to match, then screenshots without scrolling.

## Minimum font sizes (critical for mobile-first platforms)

IG Stories and feed posts are viewed on phones (~5–6.7″ screens). A 1080px-wide canvas maps to ~360 logical CSS px on a typical phone, so every CSS pixel ≈ 0.33 screen pt. Text below these minimums is illegible on device:

| Role | Minimum CSS px | On-phone equivalent | Notes |
|------|----------------|---------------------|-------|
| Body / description | **16px** | ~5pt | Anything smaller is unreadable on mobile |
| Label / caption | **18px** | ~6pt | Section labels, stat captions |
| Subtitle | **24px** | ~8pt | Taglines, feature card titles |
| Title / heading | **48px** | ~16pt | Main poster title |
| Display / hero text | **72px+** | ~24pt | Brand name, hero statements |

**Rule: never use font-size below 16px for any user-facing text.** Decorative text (watermarks, legal) can go to 12px minimum. If you can't fit content at ≥16px, cut content — don't shrink text.

## Safe zones

Keep all important content inside these inner margins:

| Platform | Safe-zone padding |
|---|---|
| `ig-post` | 50 px all sides |
| `ig-story` | 250 px top + 250 px bottom (IG UI overlays) |
| `fb-cover` | 100 px all sides |
| `x-header` | 60 px all sides |
| `print-a3` | 150 px all sides (5 mm bleed at 300dpi) |

## Base HTML skeleton to copy/paste

```html
<!doctype html>
<html lang="en">
<head>
<meta charset="utf-8">
<title>Poster</title>
<link rel="preconnect" href="https://fonts.googleapis.com">
<link rel="preconnect" href="https://fonts.gstatic.com" crossorigin>
<link href="https://fonts.googleapis.com/css2?family=Playfair+Display:wght@700;900&family=Inter:wght@400;600&display=swap" rel="stylesheet">
<style>
  :root {
    --bg:        #fff7e6;
    --text:      #1a1a1a;
    --accent:    #B8001F;
    --secondary: #4a6f4a;
    --neutral:   #d8c9a8;
  }
  html, body { margin: 0; padding: 0; }
  body {
    width: 1080px;            /* match --platform */
    height: 1080px;
    background: var(--bg);
    color: var(--text);
    font-family: 'Inter', system-ui, sans-serif;
    overflow: hidden;
    position: relative;
  }
  .display { font-family: 'Playfair Display', Georgia, serif; }
  .safe { position: absolute; inset: 50px; }  /* safe-zone container */
</style>
</head>
<body>
  <div class="safe">
    <!-- poster contents go here -->
  </div>
</body>
</html>
```

Swap the body `width`/`height`, the `.safe` inset, and the Google Fonts URL per platform/font-pair.

## Google Fonts loader

```
https://fonts.googleapis.com/css2?family=<DisplayFont>:wght@700;900&family=<BodyFont>:wght@400;600&display=swap
```

Pick the pair from `fonts.json` based on the brief's `vibe` tags. Replace spaces with `+`.

## SVG noise / grain filter

Adds subtle texture — instant "designed" feel.

```html
<svg width="0" height="0" style="position:absolute">
  <filter id="grain">
    <feTurbulence type="fractalNoise" baseFrequency="0.9" numOctaves="2" stitchTiles="stitch"/>
    <feColorMatrix type="matrix" values="0 0 0 0 0  0 0 0 0 0  0 0 0 0 0  0 0 0 0.08 0"/>
  </filter>
</svg>

<div style="position:absolute; inset:0; filter:url(#grain); pointer-events:none;"></div>
```

## CSS recipes for "enchanting"

### Mesh gradient background
```css
background:
  radial-gradient(at 20% 30%, #ffb4a2 0, transparent 50%),
  radial-gradient(at 80% 10%, #b5838d 0, transparent 50%),
  radial-gradient(at 70% 80%, #e5989b 0, transparent 50%),
  radial-gradient(at 10% 90%, #6d6875 0, transparent 50%),
  #ffcdb2;
```

### Glassmorphism panel
```css
.glass {
  background: rgba(255,255,255,0.18);
  backdrop-filter: blur(18px) saturate(1.4);
  border: 1px solid rgba(255,255,255,0.3);
  border-radius: 24px;
}
```

### Blob clip with SVG
```css
.hero-clip {
  clip-path: path("M421,72C521,12,...Z");  /* paste from haikei.app / blobmaker.app */
}
```
Or use an `<img>` with a `<clipPath id="blob">` defined in inline SVG and `clip-path: url(#blob)`.

### Text on photo — readable
```css
.title {
  text-shadow: 0 4px 24px rgba(0,0,0,0.45);
  /* or use a darkening overlay */
}
.photo-overlay::after {
  content: ""; position: absolute; inset: 0;
  background: linear-gradient(180deg, transparent 40%, rgba(0,0,0,0.55) 100%);
}
```

### Duotone photo
```css
.duotone {
  filter: grayscale(1) contrast(1.1);
  mix-blend-mode: multiply;
  background: var(--accent);
}
```

### High-contrast accent bar
```css
.accent-bar {
  position: absolute; left: 0; top: 40%;
  height: 4px; width: 60%;
  background: var(--accent);
}
```

## WCAG contrast (quick check)

- Body text on background: contrast ratio ≥ 4.5:1
- Large text (≥ 24px bold or ≥ 30px regular) on background: ≥ 3:1
- White text on photos: add a dark gradient overlay or text-shadow

When unsure, paste foreground/background hex into the contrast formula or simply lean toward higher contrast.

## Local decorative assets

Browse `assets/decorative/decorative.json` first. Reference items by relative path:

```html
<img src="../../../assets/decorative/blobs/peach-blob.svg" alt="" class="deco">
```

## Fallback asset sources (when local kit is insufficient)

Use these only if `decorative.json` has nothing matching the brief. Download the SVG locally first (don't hot-link in HTML — Playwright `networkidle` waits forever on slow CDNs).

- **Blobs / waves**: https://haikei.app, https://blobmaker.app
- **CC0 SVGs**: https://www.svgrepo.com (filter: Public Domain)
- **Illustrations**: https://undraw.co (MIT)
- **Icons**: https://lucide.dev (ISC), https://heroicons.com (MIT), https://phosphoricons.com (MIT)

## Common mistakes to avoid

- Forgetting to set `body { width / height }` to platform pixels → render is blank or cropped weird.
- Using more than 2 font families.
- Picking colors outside the extracted palette without telling the user.
- White-on-photo text without an overlay → fails WCAG, looks amateurish.
- Skipping bleed/safe zone on `print-a3` → important text gets trimmed at the print shop.
- Linking to remote SVGs/images in the HTML — Playwright may timeout. Download locally first.
- Writing banned words in poster copy (see `CLAUDE.md`).
