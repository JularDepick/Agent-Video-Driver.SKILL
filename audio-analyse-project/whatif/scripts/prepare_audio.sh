#!/usr/bin/env bash
# Decode the canonical template BGM into temporary float32 PCM files for analysis.
set -euo pipefail

ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
REPO_ROOT="$(cd "$ROOT/../.." && pwd)"
SHARED="$REPO_ROOT/audio-analyse-project/scripts/audio_io.py"
SRC="${BGM_SRC:-$REPO_ROOT/agent-video-driver/templates/whatif/bgm/electrosouls.mp3}"
OUT="$ROOT/temp"

mkdir -p "$OUT"
python3 "$SHARED" decode-f32 "$SRC" "$OUT/mono22k.f32" --sr 22050 --channels 1
python3 "$SHARED" decode-f32 "$SRC" "$OUT/stereo44k.f32" --sr 44100 --channels 2
echo "已解码: temp/mono22k.f32, temp/stereo44k.f32"