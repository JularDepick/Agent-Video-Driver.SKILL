#!/usr/bin/env bash
# 一键复现音频分析流程: 解码, 特征, 节拍网格, 段落统计, 文档校验。
set -euo pipefail

ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"

bash "$ROOT/scripts/prepare_audio.sh"

STEPS=(
  explore_audio
  tempo_fit
  phase_inspect
  rhythm_inspect
  grid_fit
  beat_features
  pattern_scan
  kick_pattern
  events
  structure_scan
  build_report_data
  lint_docs
)

for step in "${STEPS[@]}"; do
  echo "== ${step}"
  python3 "$ROOT/scripts/${step}.py"
done

# 共享工程审计: 命名, 编码, 数据格式与清单覆盖 (analysis_audit.py 位于上层共享 scripts/)
echo "== analysis_audit"
python3 "$ROOT/../scripts/analysis_audit.py" "$ROOT"

echo "流程完成: 派生数据位于 analysis/, 逐小节表位于 analysis/bar_table.md, 逐段统计位于 analysis/sections.json; PCM 缓存位于 temp/"