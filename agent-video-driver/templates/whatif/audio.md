# 假如xxxx: 配乐与拍表

本预设的默认且**强制使用**的全片配乐是同目录自带的 `bgm/electrosouls.mp3` (ELECTROSOULS 降速版, 实测 108.31 BPM). 选用 whatif 预设时, 用户未明确要求额外音频或替换音乐, 直接使用这首模板 BGM 按整小节取段, 不得改用 `scripts/music.py`, `scripts/orchestra.py` 等程序化合成, 也不得改成静默.

起工程时 `python scripts/new_project.py <项目目录> --preset whatif` 会自动把它复制到工程 `audio/bgm/electrosouls.mp3`.

## 一, 模板 BGM 参数与默认用法

| 项 | 取值 |
|:---:|:---:|
| 模板源文件 | `templates/whatif/bgm/electrosouls.mp3` |
| 工程内位置 | `audio/bgm/electrosouls.mp3` |
| 默认 BPM | 108.31 (以 `beats.py` 实测为准; 一小节约 2.216 秒, 4/4) |
| 默认时长 | 59.871 秒 = 27 小节 |
| 默认取段 | 建议 `--bars 22-48` (实测约 47.62-107.49 秒, 27 小节, 输出 59.871 秒, 含首次 Drop 与后续推进); 也可按内容换其他连续 27 小节, 但必须保持整小节切点 |
| 默认节拍 | 画面切点全部落在实测小节线; 关键屏锚点钉在 Drop 或小节重拍 |

## 二, 必做步骤 (工程根执行)

1. 实测拍表: `python scripts/beats.py audio/bgm/electrosouls.mp3 --json temp/beats.json`, 核对实测 BPM 108.31 与首拍相位, 把实测 BPM 写进 `theme.py`
2. 按小节剪出默认 27 小节: `python scripts/cut_music.py audio/bgm/electrosouls.mp3 temp/beats.json --bars 22-48 -o audio/score.wav`, 再对 `audio/score.wav` 复测 `python scripts/beats.py audio/score.wav --json temp/beats-edit.json`
3. 用实测值核对工程参数: `--dur` = 27 x 小节秒数 ≈ 59.871 秒, `timing.py script.md --bpm <实测 BPM> --bars 27 --anchor <屏号:小节号>`; 若改取其他小节数, 同步改 `theme.py` 与分镜切点
4. 导出包络挑锚点: `python scripts/audio_env.py audio/score.wav --fps 30 --bpm <实测 BPM> --anchors 6 --out temp/score_env.npz --md temp/qa/audio_bars.md`, 版图剧变, 票数反转与悬念收尾用 `--anchor` 钉在实测能量变化最大的小节
5. 交付前按 `python scripts/check_audio.py --help` 选合适档位检查响度与拍点, 并在 `credits.md` 记录模板 BGM 曲名, 文件路径与来源

## 三, 声音与画面的关系

- 电话对白是字幕与画面文字, 不是人声; 不配拨号音效时保持静默字幕, 想加提示音走通用拟音路线并在确认单里注明
- 音效只放在三段: 版图换色 (落点), 票数反转 (冲击), 悬念收尾 (停顿). 约一半切点不放音效, 避免吵
- 免责声明一屏把配乐压低或收干净, 让声明文字被看到; 不因收尾删减声明停留时间

## 四, 只有用户明确要求额外音频时才可偏离

| 路径 | 触发条件 | 做法 |
|:---:|:---:|:---:|
| 模板自带 BGM (默认且强制) | 用户未明确要求额外/替换音频 | 直接使用 `audio/bgm/electrosouls.mp3` 按整小节取段 |
| 用户自备音乐 | 用户明确提供或要求额外音频 | 走 `beats.py` 反推拍表, `cut_music.py` 按小节剪, 画面服从新拍表 |
| 旧 `scripts/music.py` 配方 | 用户明确要求程序化原创配乐 | 参考 `arrange.txt` (108.31 BPM 27 小节意图表) 重做试听与拍表, 并写明偏离预设 BGM |

未获得用户明确更换要求时, 禁止把程序化配乐或静默作为默认路线.
