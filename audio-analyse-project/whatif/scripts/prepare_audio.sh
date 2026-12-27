#!/usr/bin/env bash
# Decode the canonical template BGM into temporary float32 PCM files for analysis.
set -euo pipefail

ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
REPO_ROOT="$(cd "$ROOT/../.." && pwd)"
SHARED="$REPO_ROOT/audio-analyse-project/scripts/audio_io.py"
SHARED_DIR="$REPO_ROOT/audio-analyse-project/scripts"
# 规范 BGM 路径由共享 audio_io.resolve_preset_bgm 解析, BGM_SRC 环境变量可覆盖; 路径规则不在脚本内重复维护
# Git Bash 下路径为 /c/... 形式, 原生 Windows Python 需 Windows 形式路径, 有 cygpath 时先转换
if command -v cygpath >/dev/null 2>&1; then
  SHARED_DIR_PY="$(cygpath -m "$SHARED_DIR")"
  ROOT_PY="$(cygpath -m "$ROOT")"
else
  SHARED_DIR_PY="$SHARED_DIR"
  ROOT_PY="$ROOT"
fi
SRC="$(python3 -c "import sys; sys.path.insert(0, '$SHARED_DIR_PY'); from audio_io import resolve_preset_bgm; print(resolve_preset_bgm('$ROOT_PY', 'whatif', 'electrosouls.mp3', 'BGM_SRC'))")"
OUT="$ROOT/temp"

mkdir -p "$OUT"
python3 "$SHARED" decode-f32 "$SRC" "$OUT/mono22k.f32" --sr 22050 --channels 1
python3 "$SHARED" decode-f32 "$SRC" "$OUT/stereo44k.f32" --sr 44100 --channels 2
echo "已解码: temp/mono22k.f32, temp/stereo44k.f32"