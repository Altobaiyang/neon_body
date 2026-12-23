#!/usr/bin/env bash
set -euo pipefail

# Repeatable cloud environment bootstrap for neon_body Blender modeling pipeline.
# Installs Blender 5.2.6 LTS (Linux x64), ffmpeg, p7zip-full, and YILING0013 skills.

TOOLS_DIR="${HOME}/tools"
BLENDER_VER="5.2.6"
BLENDER_DIR="${TOOLS_DIR}/blender-${BLENDER_VER}-linux-x64"
SKILLS_DIR="${TOOLS_DIR}/skills"

mkdir -p "${TOOLS_DIR}" "${SKILLS_DIR}"

echo "[1/4] Checking system utilities (ffmpeg, 7z)..."
if ! command -v ffmpeg >/dev/null 2>&1 || ! command -v 7z >/dev/null 2>&1; then
  sudo apt-get update -qq
  sudo apt-get install -y -qq ffmpeg p7zip-full >/dev/null
fi

echo "[2/4] Checking Blender ${BLENDER_VER} LTS..."
if [ ! -x "${BLENDER_DIR}/blender" ]; then
  curl -fsSL "https://download.blender.org/release/Blender5.2/blender-${BLENDER_VER}-linux-x64.tar.xz" -o "/tmp/blender-${BLENDER_VER}.tar.xz"
  tar -xf "/tmp/blender-${BLENDER_VER}.tar.xz" -C "${TOOLS_DIR}"
  rm -f "/tmp/blender-${BLENDER_VER}.tar.xz"
fi
ln -sfn "${BLENDER_DIR}/blender" "${TOOLS_DIR}/blender"
"${TOOLS_DIR}/blender" --version | head -n 2

echo "[3/4] Checking YILING0013 skills (character-rig-craft & quad-retopology)..."
if [ ! -f "${SKILLS_DIR}/character-rig-craft/SKILL.md" ]; then
  git clone --depth 1 https://github.com/YILING0013/character-rig-craft.git "${SKILLS_DIR}/character-rig-craft"
fi
if [ ! -f "${SKILLS_DIR}/quad-retopology/SKILL.md" ]; then
  git clone --depth 1 https://github.com/YILING0013/quad-retopology.git "${SKILLS_DIR}/quad-retopology"
fi

echo "[4/4] Running smoke tests..."
python3 "${SKILLS_DIR}/character-rig-craft/scripts/kb.py" stats | head -n 3
"${TOOLS_DIR}/blender" -b --factory-startup --python-exit-code 1 \
  --python "${SKILLS_DIR}/quad-retopology/scripts/blender_smoketest.py" -- --out /tmp/retopo_smoke >/dev/null
echo "Environment ready! Blender: ${TOOLS_DIR}/blender | Skills: ${SKILLS_DIR}"
