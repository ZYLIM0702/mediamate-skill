---
name: qr
description: Use when generating a QR code from text/URL or decoding QR codes from an image. Generate supports size, error-correction level, and optional embedded logo. Decode reads PNG/JPG and prints all detected payloads.
---

# QR

## Generate

```bash
python generate.py "https://example.com" \
    --output qr.png --size 600 --ec H \
    --fg "#1a1a1a" --bg "#fff7e6" --logo logo.png
```

| Flag | Default | Notes |
|------|---------|-------|
| `--output` | `qr.png` | Output PNG path |
| `--size` | `400` | Pixel size of square output |
| `--ec` | `M` | `L|M|Q|H` error correction (use `H` if embedding a logo) |
| `--fg` | `black` | Foreground / module color (CSS name or `#rrggbb`) |
| `--bg` | `white` | Background color (CSS name or `#rrggbb`) |
| `--logo` | none | Optional center logo image (auto-fits to ~25% of QR) |

**Scanability tip:** keep high contrast between `--fg` and `--bg`. When using a logo, also set `--ec H` so the QR survives the partial occlusion.

## Decode

```bash
python decode.py poster.png
```

Prints each payload on its own line. Exit non-zero if none found.

## Backends
- `qrcode` + `Pillow` for generate
- `pyzbar` for decode (system needs `zbar`; `brew install zbar`)
