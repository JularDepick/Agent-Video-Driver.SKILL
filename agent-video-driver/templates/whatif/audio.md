# 假如xxxx: 配乐与拍表

本预设的默认 BGM 是**用户自备**的系列常用曲目: ELECTROSOULS (常见 HARDX 原版与 NX!ZE slowed 等版本, 不同平台与版本时长不一). 该曲版权归原作者与权利人所有, 本技能不打包音频文件, 不提供下载地址, 也不自动合成该曲.

## 一, 自备 BGM 路线 (默认)

1. 用户把音频放到工程 `audio/bgm.<mp3|wav|m4a>`, 并说明曲目名与来源
2. 反推拍表: `python scripts/beats.py audio/bgm.mp3 --json temp/beats.json`
3. 把实测 BPM 与首拍相位给用户看一遍确认; `beats.json` 的逐小节响度变化清单直接用于挑转折点
4. 时长与曲目对不上时, 按小节剪接: `python scripts/loops.py audio/bgm.mp3` 找接缝, 再 `python scripts/cut_music.py audio/bgm.mp3 temp/beats.json --bars 1-12 12-20 20-end -o audio/music-edit.wav`, 输出复测 `python scripts/beats.py audio/music-edit.wav --json temp/beats-edit.json`
5. 用实测值重建工程参数或直接写进 `theme.py`: `--bpm` 取实测 BPM, `--dur` 取选定小节数乘小节秒数; 重新跑 `python scripts/timing.py script.md --bpm <实测 BPM> --bars <小节数> --anchor <屏号:小节号>`
6. 合出最终 `audio/score.wav` 后导出包络并挑锚点: `python scripts/audio_env.py audio/score.wav --fps <帧率> --bpm <BPM> --anchors 6 --out temp/score_env.npz --md temp/qa/audio_bars.md`, 关键句 (版图剧变, 票数反转, 悬念收尾) 用 `--anchor` 钉在实测能量变化最大的小节

注意: 预设默认的 96 BPM 与 60 秒只是没有自备音频时的占位时间网格, 有实测音频时一律以实测拍表为准.

## 二, 无自备音频时的退回路线

用户没有音频或要求原创配乐时, 用通用合成引擎: `python scripts/music.py 60 96 audio/score.wav "8.75,17.5,27.5,40,50,57.5" audio --arrange-file arrange.txt`. `arrange.txt` 是 24 小节意图表, 改行数必须等于 `ceil(DUR / 2.5)`; 客观体检 `python scripts/check_audio.py audio/score.wav 96 --engine keyboard`.

这条路线产出的是通用键盘电子底乐, 不是 ELECTROSOULS, 交付时要如实说明.

## 三, 声音与画面的关系

- 电话对白是字幕与画面文字, 不是人声; 不配拨号音效时保持静默字幕, 想加提示音走通用拟音路线并在确认单里注明
- 音效只放在三段: 版图换色 (落点), 票数反转 (冲击), 悬念收尾 (停顿). 约一半切点不放音效, 避免吵
- 免责声明一屏把配乐压低或收干净, 让声明文字被看到

## 四, 交付与声明

- 用户自备音乐时, `credits.md` 写明曲目名, 艺人, 版本与来源链接, 版权由用户确认
- 禁止把自备 BGM 转成频谱图, 采样重排或当作程序化配乐复刻后对外声称"原创"
- 片尾声明与音乐声量无关, 不因配乐收尾而删减声明停留时间