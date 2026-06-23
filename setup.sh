#!/usr/bin/env bash
# media-comm-skills setup
# Creates a single .venv at the repo root and installs all Python dependencies.
# Run once: bash setup.sh
# Re-run anytime to update packages.

set -euo pipefail

REPO="$(cd "$(dirname "$0")" && pwd)"
VENV="$REPO/.venv"

# ── Pick Python ───────────────────────────────────────────────────────────────
# Prefer Homebrew 3.13 (stable, avoids pip TLS bug in 3.14).
if command -v /opt/homebrew/bin/python3.13 &>/dev/null; then
    PY=/opt/homebrew/bin/python3.13
elif command -v /usr/local/bin/python3.13 &>/dev/null; then
    PY=/usr/local/bin/python3.13
elif command -v python3.12 &>/dev/null; then
    PY=$(command -v python3.12)
else
    PY=$(command -v python3)
fi

echo "Using Python: $PY ($($PY --version))"

# ── System dependencies ───────────────────────────────────────────────────────
echo ""
echo "Checking system dependencies..."

if ! command -v ffmpeg &>/dev/null; then
    echo "  ✗ ffmpeg not found — install with: brew install ffmpeg"
else
    echo "  ✓ ffmpeg"
fi

if ! command -v java &>/dev/null; then
    echo "  ✗ java not found (needed by language-tool-python) — install with: brew install openjdk@11"
else
    echo "  ✓ java"
fi

# ── Virtual environment ───────────────────────────────────────────────────────
echo ""
if [ -d "$VENV" ]; then
    echo "Updating existing venv at .venv ..."
else
    echo "Creating venv at .venv ..."
    "$PY" -m venv "$VENV"
fi

"$VENV/bin/pip" install --upgrade pip --quiet

# ── Core packages ─────────────────────────────────────────────────────────────
echo "Installing packages from requirements.txt ..."
"$VENV/bin/pip" install -r "$REPO/requirements.txt"

# ── Playwright Chromium (poster generation) ────────────────────────────────────
echo ""
echo "Installing Chromium for poster generation ..."
"$VENV/bin/python3" -m playwright install chromium

# ── Optional: PaddleOCR (large download, poster audit OCR only) ───────────────
echo ""
echo "Optional: PaddleOCR for poster text extraction (~1 GB download)"
read -r -p "Install PaddleOCR now? [y/N] " yn
if [[ "$yn" =~ ^[Yy] ]]; then
    "$VENV/bin/pip" install paddlepaddle paddleocr
    echo "  ✓ PaddleOCR installed"
else
    echo "  Skipped. Run later: .venv/bin/pip install paddlepaddle paddleocr"
fi

# ── video-toolkit (separate venv, external plugin) ───────────────────────────
echo ""
echo "video-toolkit uses its own venv at ~/.claude/skills/video-toolkit/.venv/"
if [ ! -d "$HOME/.claude/skills/video-toolkit/.venv" ]; then
    echo "  Not set up yet. Run:"
    echo "    bash ~/.claude/skills/video-toolkit/scripts/install_dependencies.sh"
    echo "  Then set your Gemini key:"
    echo "    ~/.claude/skills/video-toolkit/.venv/bin/python3 \\"
    echo "      ~/.claude/skills/video-toolkit/scripts/setup_api_keys.py gemini YOUR_KEY"
else
    echo "  ✓ Already installed"
fi

# ── Storyboard optional deps ──────────────────────────────────────────────────
echo ""
echo "Storyboard optional dependencies:"
echo "  SAM2 (complex background removal):"
echo "    pip install git+https://github.com/facebookresearch/sam2.git"
echo "    wget https://dl.fbaipublicfiles.com/segment_anything_2/sam2_hiera_small.pt"

# ── Done ──────────────────────────────────────────────────────────────────────
echo ""
echo "Done! Activate the venv with:"
echo "  source .venv/bin/activate"
echo ""
echo "Or run scripts directly with:"
echo "  .venv/bin/python3 reporting/news-quality/analyze.py ..."
