#!/bin/sh
# Installs everything Wiki Video needs. Safe to run again: finished steps are skipped.
cd "$(dirname "$0")" || exit 1
PATH="/opt/homebrew/bin:/usr/local/bin:$PATH"
stop() { printf '\nSTOPPED: %s\n' "$1"; exit 1; }
step() { printf '\n== %s\n' "$1"; }
MODEL=gemma4:12b

step "1/6 Checking this Mac"
[ "$(uname -s)" = Darwin ] && [ "$(sysctl -n hw.optional.arm64 2>/dev/null)" = 1 ] || stop "Wiki Video needs a Mac with an Apple chip (M1 or newer)."
GB=$(($(sysctl -n hw.memsize) / 1073741824)); [ "$GB" -ge 16 ] || stop "This Mac has $GB GB of memory. The AI model needs at least 16 GB."
[ "$GB" -ge 24 ] || echo "Note: $GB GB of memory may be tight. Close other programs while a video is being made."
command -v brew >/dev/null || stop "Homebrew is missing. Install it from https://brew.sh and run this file again."
command -v ollama >/dev/null || [ -d /Applications/Ollama.app ] || stop "Ollama is missing. Install it from https://ollama.com/download, open it once and run this file again."
command -v ollama >/dev/null || PATH="$PATH:/Applications/Ollama.app/Contents/Resources"
curl -s -m 2 http://127.0.0.1:11434/api/version >/dev/null || { open -a Ollama 2>/dev/null || (ollama serve >/dev/null 2>&1 &); sleep 6; }
curl -s -m 5 http://127.0.0.1:11434/api/version >/dev/null || stop "Ollama does not answer. Open the Ollama app and run this file again."
HAVE=$(ollama list | grep -c "^$MODEL ")
FREE=$(($(df -k . | awk 'NR==2{print $4}') / 1048576)); NEED=$([ "$HAVE" -gt 0 ] && echo 3 || echo 12)
[ "$FREE" -ge "$NEED" ] || stop "Only $FREE GB of disk space is free. $NEED GB is needed."

step "2/6 Python and FFmpeg (from Homebrew)"
for f in python@3.12 ffmpeg; do brew list "$f" >/dev/null 2>&1 || brew install "$f" || stop "Homebrew could not install $f."; done

step "3/6 Python parts"
PY="$(brew --prefix python@3.12)/bin/python3.12"
[ -x .venv/bin/python ] || "$PY" -m venv .venv || stop "Python could not make its folder."
.venv/bin/python -m pip install -q --disable-pip-version-check -r requirements.txt || stop "The Python parts could not be downloaded."
.venv/bin/python -m playwright install --only-shell chromium || stop "The drawing browser could not be downloaded."

# get URL FILE SHA256: download once, and keep the file only if it is exactly the right one
get() {
  [ -f "$2" ] && return 0
  curl -fL --progress-bar -o "$2.part" "$1" || stop "Download failed: $1"
  echo "$3  $2.part" | shasum -a 256 -c - >/dev/null 2>&1 || { rm -f "$2.part"; stop "This download was damaged: $1. Please run this file again."; }
  mv "$2.part" "$2"
}

step "4/6 Voice (350 MB)"
mkdir -p models node_modules/three
K=https://github.com/thewh1teagle/kokoro-onnx/releases/download/model-files-v1.0
get $K/kokoro-v1.0.onnx models/kokoro-v1.0.onnx 7d5df8ecf7d4b1878015a32686053fd0eebe2bc377234608764cc0ef3636a6c5
get $K/voices-v1.0.bin models/voices-v1.0.bin bca610b8308e8d99f32e6fe4197e7ec01679264efed0cac9140fe9c29f1fbf7d

step "5/6 Drawing engine (Three.js)"
[ -f node_modules/three/build/three.module.js ] || { get https://registry.npmjs.org/three/-/three-0.186.1.tgz node_modules/three.tgz 8cd068708ea44f2c73c944b1cead2ba2f0d5c15c8fc194e5700f4e4f4a033fe7
  tar -xzf node_modules/three.tgz -C node_modules/three --strip-components 1 && rm node_modules/three.tgz || stop "Three.js could not be unpacked."; }

step "6/6 AI model (8 GB, this takes a while)"
[ "$HAVE" -gt 0 ] || ollama pull "$MODEL" || stop "The AI model could not be downloaded. Run this file again to continue."

.venv/bin/python test/test_checks.py && .venv/bin/python test/test_plan.py || stop "The self-test failed."
touch .venv/installed
printf '\nREADY. To start the program, now and every next time:\n  1. Open this folder: %s\n  2. Double-click "Start Wiki Video.command"\nThe page opens in your browser. Paste a Wikipedia link there and press "Make video".\n' "$PWD"
