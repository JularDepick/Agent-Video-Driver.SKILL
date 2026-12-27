# scripts 说明

本目录存放跨音频分析工程复用的通用工具。工程专属流程留在各工程的 `scripts/` 下, 通用能力只在此处维护一份, 由各工程通过相对路径导入或命令行调用。

## 一、工具清单

| 模块 | 职责 | 主要接口 |
|:---:|:---:|:---:|
| `audio_io.py` | 音频解码, 读取, 探测, 哈希与模板 BGM 路径解析 | `decode_f32`, `decode_wav`, `read_f32`, `read_wav_mono`, `probe`, `file_md5`, `resolve_preset_bgm` |
| `audio_features.py` | STFT, 能量, 频带, 对数谱通量, Mel 起音, 时域 RMS 包络, 节拍候选与网格打分 | `stft_magnitude`, `band_energy`, `energy_and_centroid`, `log_flux_bands`, `mel_onset_strength`, `spectral_flux_band`, `frame_rms_envelope`, `window_peak`, `normalize_flux`, `tempo_candidates_acf`, `fft_tempo_peak`, `grid_score` |
| `beat_grid.py` | 起音峰检测, 圆周统计定相, 线性回归精修, 网格生成 | `peak_times`, `circular_grid_fit`, `refine_linear_grid`, `build_grid`, `fit_eighth_grid`, `phase_histogram` |
| `doc_lint.py` | Markdown 标点, emoji, 禁忌词, 表格格式校验 | `check_markdown`, `lint_paths`, 命令行入口 |
| `artifact_zip.py` | 资产包分批暂存, zip 构建, 清单与可选哈希校验 | `build_asset_package`, `md5_file`, `md5_bytes` |
| `analysis_audit.py` | 分析工程命名, 编码, CSV, JSON, NPY 与 NPZ 格式及数据清单审计 | 命令行入口, `audit_project` |

## 二、命令行用法

在仓库根目录执行:

```bash
# 解码为 f32le 单声道或双声道 PCM
python3 audio-analyse-project/scripts/audio_io.py decode-f32 input.mp3 temp/mono.f32 --sr 22050 --channels 1

# 解码为 16-bit WAV
python3 audio-analyse-project/scripts/audio_io.py decode-wav input.mp3 temp/check.wav --sr 44100 --channels 1

# 查看元数据与 MD5
python3 audio-analyse-project/scripts/audio_io.py probe input.mp3
python3 audio-analyse-project/scripts/audio_io.py md5 input.mp3

# 校验文档(路径相对 --root)
python3 audio-analyse-project/scripts/doc_lint.py --root audio-analyse-project/whatif \
  docs/audio-rhythm-analysis.md AGENTS.project.md README.md scripts/README.md

# 审计分析工程中间数据的命名, 编码与格式
python3 audio-analyse-project/scripts/analysis_audit.py audio-analyse-project/vke audio-analyse-project/whatif
```

## 三、在 Python 中导入

单文件脚本可以按以下顺序查找共享目录, 兼容仓库布局与资产包内的 `scripts/shared/` 布局:

```python
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
for shared in (HERE.parents[1] / "scripts", HERE / "shared"):
    if (shared / "audio_io.py").is_file():
        sys.path.insert(0, str(shared))
        break

from audio_io import resolve_preset_bgm
from audio_features import stft_magnitude
```

辅助脚本已按此方式接入: whatif 的 `prepare_audio.sh` 调用 `audio_io.py`, `explore_audio.py`, `tempo_fit.py`, `rhythm_inspect.py`, `grid_fit.py`, `lint_docs.py` 使用共享模块; vke 的 `analyze_audio.py` 与 `build_package.py` 使用共享模块。

## 四、模板 BGM 路径约定

- 规范 BGM 唯一存放在主技能包: `agent-video-driver/templates/<preset>/bgm/<file>.mp3`。
- 音频分析工程内允许在 `audio/` 放置本地 MP3 副本; 各工程 `.gitignore` 必须忽略 `audio/` 与 `*.mp3`, 保证这些副本不入库且同一 MP3 不在仓库出现多个提交副本。
- 使用 `resolve_preset_bgm(project_root, preset, filename, env_var="BGM_SRC")` 解析规范路径, 支持通过环境变量临时覆盖。
- 各工程 `README.md` 必须提供指向规范 BGM 的相对链接。

## 五、资产包约定

`build_asset_package()` 接受源路径与包内目标路径的映射, 例如:

```python
entries = [
    ("README.md", "README.md"),
    ("../../agent-video-driver/templates/whatif/bgm/electrosouls.mp3", "audio/electrosouls.mp3"),
    ("../scripts/audio_features.py", "scripts/shared/audio_features.py"),
]
result = build_asset_package(
    ROOT,
    "whatif-bgm-package-v1.0.0",
    entries,
    ROOT / "release" / "whatif-bgm-package-v1.0.0.zip",
    checksum_dest="audio/electrosouls.mp3",
    expected_checksum="...",
)
```

函数会校验源文件存在性, 可选校验源文件哈希, 构建 zip 并检查包内清单是否缺失或多余。

## 六、维护约定

- 通用模块不写死某一首歌的 BPM, 段落, 时长或文件名; 这些常量保留在工程脚本或 `AGENTS.project.md`。
- 新增共享能力时同步更新本 README 的接口表与使用示例。
- 修改通用模块后, 至少运行相关工程的语法检查, 文档校验与 `analysis_audit.py`; 条件允许时执行一遍完整分析流水线核对输出。
- `analysis_audit.py` 校验 `analysis/` 下命名, UTF-8 无 BOM 与 LF 换行, CSV 列数一致, JSON 合法且无 NaN 或 Infinity, NPY 或 NPZ 不含 object 数组, 图表与调研底稿命名, 每个文件是否在 `analysis/README.md` 登记; 同时检查工程 `scripts/` 不出现共享通用脚本副本, 且工程 `README.md` 与 `AGENTS.project.md` 用相对路径链接到本文件 (源仓库为 `../scripts/README.md`)。
- `doc_lint.py` 的默认规则面向音频分析工程文档; 需要不同规则时通过函数参数传入自定义字典或列表。