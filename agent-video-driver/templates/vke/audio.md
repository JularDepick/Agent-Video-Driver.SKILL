# 原版经典 BGM 使用说明 (Vibe 知识大赏)

本预设的默认且**强制使用**的全片配乐是同目录自带的 `bgm/we-never.mp3` (We Never). 选用 vke 预设时, 用户未明确要求额外音频或替换音乐, 直接使用这首模板 BGM, 不得改用 `scripts/music.py`, `scripts/orchestra.py` 等程序化合成, 也不得改成静默.

起工程时 `python scripts/new_project.py <项目目录> --preset vke` 会自动把它复制到工程 `audio/bgm/we-never.mp3`.

## 一, 模板 BGM 参数与默认用法

| 项 | 取值 |
|:---:|:---:|
| 模板源文件 | `templates/vke/bgm/we-never.mp3` |
| 工程内位置 | `audio/bgm/we-never.mp3` |
| 默认 BPM | 112.91 (以 `beats.py` 实测为准; 一小节约 2.126 秒, 4/4) |
| 默认时长 | 159.895 秒 (整首模板 BGM; 分析按 76 个索引小节计, 末小节为尾韵残段, 排程取整 75 个整小节) |
| 默认切法 | 整首直接用: 复制或重封装成 `audio/score.wav`; 画面切点全部落在实测小节线 |
| 可选剪短 | 需要 75 到 140 秒时仍从同一首 BGM 按整小节裁剪 (如 `--bars 9-74` 取 66 小节 140.3 秒), 不换曲 |

## 二, 必做步骤 (工程根执行)

1. 实测拍表: `python scripts/beats.py audio/bgm/we-never.mp3 --json temp/beats.json`, 用实测 BPM 与首拍相位写进 `theme.py` 的 `BPM` 与切点
2. 得到 `audio/score.wav`: 整首用时直接转封装为双声道 WAV, 保留源采样率不上采: `ffmpeg -y -i audio/bgm/we-never.mp3 -ac 2 audio/score.wav` (MP3 源常见 44.1 kHz, 保留整首 159.895 秒); 需要剪短时才用 `python scripts/cut_music.py audio/bgm/we-never.mp3 temp/beats.json --bars 9-74 -o audio/score.wav` 按整小节裁切, 该脚本输出同样保留源采样率, 剪完复测 `beats.py audio/score.wav`. 中间件 `score.wav` 允许 44.1 kHz; 统一上采到 48 kHz 发生在成片混音与编码链路 (`assemble_core.py` 的 `mix_and_normalize` 带 `-ar 48000`), 交付 AAC 为 48 kHz, 切分链路不做重采样
3. 导出包络挑锚点: `python scripts/audio_env.py audio/score.wav --fps 30 --bpm 112.91 --anchors 6 --out temp/score_env.npz --md temp/qa/audio_bars.md`, 关键句优先钉在实测能量变化最大的小节
4. 拟音按通用拟音纪律做 (`scripts/sfx.py`), 不覆盖 BGM 主体; 客观检查按 `python scripts/check_audio.py --help` 选合适档位, 交付前核验集成响度与真峰
5. 在 `credits.md` 记录模板 BGM 的曲名, 文件路径与来源; 需要署名按确认单口径处理

## 三, 只有用户明确要求额外音频时才可偏离

| 路径 | 触发条件 | 做法 |
|:---:|:---:|:---:|
| 模板自带 BGM (默认且强制) | 用户未明确要求额外/替换音频 | 直接使用 `audio/bgm/we-never.mp3` |
| 用户自备音乐 | 用户明确提供或要求额外音频 | 走 `beats.py` 反推拍表, `cut_music.py` 按小节剪, 画面服从新拍表 |
| 旧 `scripts/music.py` 配方 | 用户明确要求程序化原创配乐 | 参考 `arrange.txt` (112.91 BPM 75 个整小节意图表) 重做试听与拍表, 并写明偏离预设 BGM |

未获得用户明确更换要求时, 禁止把程序化配乐或静默作为默认路线.
