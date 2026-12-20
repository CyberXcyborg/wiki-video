#!/bin/sh
# Double-click to open the page. Starts Ollama first if it is not running.
cd "$(dirname "$0")" || exit 1
PATH="/usr/local/bin:/opt/homebrew/bin:$PATH"
[ -f .venv/installed ] || { echo "Please run install.command first."; exit 1; }
curl -s -m 2 http://127.0.0.1:11434/api/version >/dev/null || { open -a Ollama 2>/dev/null || (ollama serve >/dev/null 2>&1 &); sleep 4; }
exec .venv/bin/python server.py
