#!/usr/bin/env bash
# whisper-piper-stack installer — downloads models, builds whisper.cpp.
# Tested on Ubuntu 22.04+, Debian 12, macOS (with brew).

set -euo pipefail

REPO_ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
MODELS_DIR="$REPO_ROOT/models"
VOICES_DIR="$REPO_ROOT/voices"
WHISPER_DIR="$REPO_ROOT/whisper.cpp"

echo "==> Installing system deps"
if command -v apt-get >/dev/null; then
    sudo apt-get update -qq
    sudo apt-get install -y --no-install-recommends git build-essential cmake libsndfile1 alsa-utils
elif command -v brew >/dev/null; then
    brew install cmake libsndfile
else
    echo "Unsupported package manager. Install: git, build-essential, cmake, libsndfile manually."
    exit 1
fi

echo "==> Cloning + building whisper.cpp"
if [[ ! -d "$WHISPER_DIR" ]]; then
    git clone --depth 1 https://github.com/ggerganov/whisper.cpp.git "$WHISPER_DIR"
fi
cd "$WHISPER_DIR"
make -j$(nproc 2>/dev/null || sysctl -n hw.ncpu || echo 4)

echo "==> Downloading Whisper model (base, ~150 MB)"
mkdir -p "$MODELS_DIR"
if [[ ! -f "$MODELS_DIR/ggml-base.bin" ]]; then
    curl -L "https://huggingface.co/ggerganov/whisper.cpp/resolve/main/ggml-base.bin" \
        -o "$MODELS_DIR/ggml-base.bin"
fi

echo "==> Installing Piper TTS"
pip install --user piper-tts

echo "==> Downloading Piper voice (de_DE Thorsten medium, ~70 MB)"
mkdir -p "$VOICES_DIR"
for f in de_DE-thorsten-medium.onnx de_DE-thorsten-medium.onnx.json; do
    if [[ ! -f "$VOICES_DIR/$f" ]]; then
        curl -L "https://huggingface.co/rhasspy/piper-voices/resolve/main/de/de_DE/thorsten/medium/$f" \
            -o "$VOICES_DIR/$f"
    fi
done

echo "==> Installing Python deps"
cd "$REPO_ROOT"
pip install --user -e .

echo ""
echo "Done. Try:"
echo "  export ANTHROPIC_API_KEY=sk-ant-..."
echo "  python -m stack.demo"
