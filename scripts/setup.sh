#!/usr/bin/env bash
# One-time setup: Three.js + Vite (npm) and Blender as a Python module (bpy, headless).
# Needs Node 18+ and Python 3.11+ (bpy 5.x wheels exist for Linux, macOS and Windows).
set -euo pipefail
cd "$(dirname "$0")/.."
npm install
python3 -m venv .venv-blender
.venv-blender/bin/pip install --upgrade pip bpy
.venv-blender/bin/python -c "import bpy; print('Blender', bpy.app.version_string, 'ready')"
echo "Optional for video export: npm i -D playwright && npx playwright install chromium, plus ffmpeg"
