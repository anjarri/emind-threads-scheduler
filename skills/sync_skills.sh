#!/usr/bin/env bash
set -euo pipefail
ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
mkdir -p "$HOME/.gemini/skills/emind-workflow/scripts" "$HOME/.gemini/skills/yt-auto-upload/scripts"
cp "$ROOT/emind-workflow/SKILL.md" "$HOME/.gemini/skills/emind-workflow/SKILL.md"
cp "$ROOT/emind-workflow/scripts/zernio_upload.py" "$HOME/.gemini/skills/emind-workflow/scripts/zernio_upload.py"
cp "$ROOT/yt-auto-upload/scripts/yt_upload.py" "$HOME/.gemini/skills/yt-auto-upload/scripts/yt_upload.py"
echo "Synced emind-workflow and yt_upload.py into $HOME/.gemini/skills/"
