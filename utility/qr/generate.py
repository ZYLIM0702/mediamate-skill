"""Generate a QR code PNG from text or URL.

Usage:
    python generate.py "https://example.com"
    python generate.py "hello" --output hi.png --size 600 --ec H --logo logo.png
"""
from __future__ import annotations

import argparse
import sys
from pathlib import Path
from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from PIL.Image import Image as PILImage

EC_MAP = {"L": "ERROR_CORRECT_L", "M": "ERROR_CORRECT_M", "Q": "ERROR_CORRECT_Q", "H": "ERROR_CORRECT_H"}


def make_qr(
    data: str,
    size: int = 400,
    ec: str = "M",
    logo: Path | None = None,
    fg: str = "black",
    bg: str = "white",
) -> "PILImage":
    import qrcode
    from PIL import Image

    ec_const = getattr(qrcode.constants, EC_MAP[ec.upper()])
    qr = qrcode.QRCode(error_correction=ec_const, box_size=10, border=2)
    qr.add_data(data)
    qr.make(fit=True)
    img = qr.make_image(fill_color=fg, back_color=bg).convert("RGB")
    img = img.resize((size, size), Image.NEAREST)

    if logo is not None:
        with Image.open(logo) as lg:
            lg = lg.convert("RGBA")
            lg_size = size // 4
            lg.thumbnail((lg_size, lg_size))
            x = (size - lg.size[0]) // 2
            y = (size - lg.size[1]) // 2
            img.paste(lg, (x, y), mask=lg)
    return img


def main() -> None:
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("data")
    p.add_argument("--output", type=Path, default=Path("qr.png"))
    p.add_argument("--size", type=int, default=400)
    p.add_argument("--ec", default="M", choices=list(EC_MAP))
    p.add_argument("--logo", type=Path, default=None)
    p.add_argument("--fg", default="black", help='Foreground color (name or "#rrggbb")')
    p.add_argument("--bg", default="white", help='Background color (name or "#rrggbb")')
    args = p.parse_args()

    if args.logo and not args.logo.exists():
        sys.exit(f"error: logo {args.logo} not found")
    args.output.parent.mkdir(parents=True, exist_ok=True)
    img = make_qr(args.data, size=args.size, ec=args.ec, logo=args.logo, fg=args.fg, bg=args.bg)
    img.save(args.output)
    print(f"wrote {args.output}")


if __name__ == "__main__":
    main()
