#!/usr/bin/env bash
# Bootstrap a fresh machine for one loop (< 5 min). Idempotent. Writes out/versions.json.
#   Blender : tools/blender (official Linux build) -> fallback .venv with pip bpy
#   Node    : npm install (package.json pins @gltf-transform/cli, playwright, three)
#   Browser : Playwright Chromium; if it can't download, eval falls back to static G2 checks
set -uo pipefail
cd "$(dirname "$0")/.."
BLENDER_SERIES="${BLENDER_SERIES:-5.3}"
BLENDER_VERSION="${BLENDER_VERSION:-5.3.1}"
BPY_VERSION="${BPY_VERSION:-5.3.1}"
mkdir -p out tools
log() { echo "[bootstrap] $*"; }

blender_mode="none"
if command -v blender >/dev/null 2>&1 || [ -x tools/blender/blender ]; then
  blender_mode="binary"
else
  url="https://download.blender.org/release/Blender${BLENDER_SERIES}/blender-${BLENDER_VERSION}-linux-x64.tar.xz"
  log "downloading $url"
  if curl -fsSL --max-time 180 "$url" -o out/blender.tar.xz; then
    mkdir -p tools/blender && tar -xJf out/blender.tar.xz -C tools/blender --strip-components=1 && rm -f out/blender.tar.xz
    blender_mode="binary"
  else
    log "official Blender build not reachable; falling back to pip bpy==${BPY_VERSION}"
  fi
fi
if [ "$blender_mode" = "none" ]; then
  [ -x .venv/bin/python ] || python3 -m venv .venv
  if .venv/bin/python -c "import bpy" 2>/dev/null || .venv/bin/pip install -q "bpy==${BPY_VERSION}"; then
    blender_mode="pip-bpy"
  else
    log "ERROR: no Blender available (bpy wheels need the matching Python, e.g. 3.13 for 5.3)"
  fi
fi

log "npm install"
npm install --no-audit --no-fund --loglevel=error || log "WARN: npm install failed"

log "playwright chromium"
browser="missing"
if npx --no-install playwright install chromium >out/playwright_install.log 2>&1; then browser="chromium"; else
  log "WARN: Playwright Chromium unavailable; eval G2 runs static checks (see state/BLOCKERS.md)"; fi

# optional: Khronos reference GLSL compiler, used by eval/smoke.mjs to compile the viewer's shaders
command -v glslangValidator >/dev/null 2>&1 || apt-get install -y -q glslang-tools >out/glslang_install.log 2>&1 \
  || log "WARN: glslang-tools not installed; viewer shaders are not compile-checked"

bver=""
case "$blender_mode" in
  binary) bin=$(command -v blender || echo tools/blender/blender); bver=$("$bin" -b --version 2>/dev/null | head -1) ;;
  pip-bpy) bver=$(.venv/bin/python -c "import bpy;print('bpy', bpy.app.version_string)" 2>/dev/null) ;;
esac
cat > out/versions.json <<JSON
{"blender_mode": "$blender_mode", "blender": "$bver", "python": "$(python3 --version 2>&1)",
 "node": "$(node --version 2>/dev/null)", "gltf_transform": "$(npx --no-install gltf-transform --version 2>/dev/null | tail -1)",
 "playwright": "$(npx --no-install playwright --version 2>/dev/null)", "browser": "$browser"}
JSON
cat out/versions.json
[ "$blender_mode" != "none" ]
