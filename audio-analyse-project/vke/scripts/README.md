# vke 脚本说明

本目录保存 vke 音频分析工程专属脚本。跨音频分析工程通用工具位于 [`../../scripts/`](../../scripts/README.md), 本工程脚本通过相对路径导入。

| 脚本 | 用途 | 输入 | 输出 |
|:---:|:---:|:---:|:---:|
| `analyze_audio.py` | 鼓点, 节拍, 结构分析与图表生成 | 规范 BGM(路径相对 `vke/` 工程根目录) `../../agent-video-driver/templates/vke/bgm/we-never.mp3` | `analysis/` 下 CSV, JSON 与图表 |
| `build_package.py` | 组装并校验 vke 资产包 | 工程文件与模板 BGM | `release/vke-we-never-bgm-package-v1.0.0.zip` |

## 使用

在 `audio-analyse-project/vke/` 根目录执行:

```bash
python3 scripts/analyze_audio.py
python3 scripts/build_package.py
```

依赖: Python 3.12, NumPy 1.26, SciPy 1.17, Matplotlib 3.11, ffmpeg, ffprobe(Windows 下需将 ffmpeg/ffprobe 加入 PATH, 命令行可用 Git Bash 或 WSL; 脚本本身不依赖 shell)。可通过 `BGM_SRC` 环境变量临时替换音频源; 未设置时自动解析主工程模板目录中的规范 BGM。