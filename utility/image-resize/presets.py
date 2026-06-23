"""Platform image-size presets (WxH in pixels)."""
from __future__ import annotations

PRESETS: dict[str, tuple[int, int]] = {
    # Instagram
    "ig-square": (1080, 1080),
    "ig-portrait": (1080, 1350),
    "ig-landscape": (1080, 566),
    "ig-story": (1080, 1920),
    "ig-reel": (1080, 1920),
    # X / Twitter
    "x-post": (1600, 900),
    "x-square": (1080, 1080),
    "x-header": (1500, 500),
    # Facebook
    "fb-post": (1200, 630),
    "fb-cover": (820, 312),
    # LinkedIn
    "linkedin-post": (1200, 627),
    "linkedin-banner": (1584, 396),
    # YouTube
    "yt-thumb": (1280, 720),
    "yt-banner": (2560, 1440),
    # TikTok
    "tiktok": (1080, 1920),
    # Print-friendly
    "a4-portrait-300dpi": (2480, 3508),
    "a4-landscape-300dpi": (3508, 2480),
}


def get(name: str) -> tuple[int, int]:
    if name not in PRESETS:
        raise KeyError(f"unknown preset: {name}. Available: {sorted(PRESETS)}")
    return PRESETS[name]
