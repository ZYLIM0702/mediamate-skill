---
name: image-resize
description: Use when resizing an image to a platform-specific preset (Instagram post/story/reel, X, Facebook, LinkedIn, YouTube thumbnail, TikTok) or to an arbitrary WxH. Supports fit modes (contain with padding, cover with crop, stretch). Batch mode resizes one image to many presets in one call.
---

# Image Resize

## When to use
- Export the same poster for IG + X + LinkedIn
- Make a YouTube thumbnail
- Fit a banner to LinkedIn dimensions

## CLI

```bash
# single preset
python resize.py poster.png --preset ig-square --fit cover

# arbitrary size
python resize.py poster.png --size 1200x630 --fit contain --bg "#ffffff"

# batch — all listed presets
python resize.py poster.png --preset ig-square,ig-story,x-post,linkedin-post,yt-thumb
```

## Presets

| Key | WxH | Use |
|-----|-----|-----|
| `ig-square` | 1080x1080 | Instagram feed square |
| `ig-portrait` | 1080x1350 | Instagram feed portrait |
| `ig-story` | 1080x1920 | Instagram story / reel |
| `x-post` | 1600x900 | X (Twitter) inline image |
| `x-square` | 1080x1080 | X square |
| `fb-post` | 1200x630 | Facebook link / post |
| `linkedin-post` | 1200x627 | LinkedIn post |
| `linkedin-banner` | 1584x396 | LinkedIn profile banner |
| `yt-thumb` | 1280x720 | YouTube thumbnail |
| `tiktok` | 1080x1920 | TikTok vertical |

Full list in `presets.py`.

## Fit modes
- `cover` — fill target, crop overflow (default)
- `contain` — fit inside target, pad with `--bg`
- `stretch` — distort to fit

## Output naming
`<stem>_<preset>.<ext>` → e.g. `poster_ig-square.png`
