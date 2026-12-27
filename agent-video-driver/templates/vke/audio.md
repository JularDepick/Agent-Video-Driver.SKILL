# 原版经典 BGM 配方 (Vibe 知识大赏)

本预设的默认声音是一条由内置键盘电子引擎 `scripts/music.py` 合成的 100 BPM 纪录片感配乐. 它不依赖任何外部音频素材, 参数锁定成"原版经典 BGM": 换片时不换配方, 只换片长对应的切点与意图表.

## 一, 配方本体

| 项 | 取值 |
|:---:|:---:|
| 引擎 | `scripts/music.py` (毛毡钢琴, 电钢主奏, pad 底, 正弦低音, 软底鼓, 软边击, 钟琴) |
| BPM | 100 (一拍 0.6 秒, 一小节 2.4 秒, 4/4) |
| 默认时长 | 108.000 秒 = 45 小节 |
| 和弦循环 | 8 小节一轮: Cmaj7 Am7 Fmaj7 G6 Cmaj7 Em7 Fmaj7 G6 |
| 编排方式 | 逐小节意图表 `--arrange-file arrange.txt` (45 行对应 45 小节) |
| 切点 (108 秒参考) | `7.2,16.8,26.4,36,50.4,64.8,79.2,91.2,103.2` (第 4,8,12,16,22,28,34,39,44 小节起点) |
| 母带链 | `scripts/dsp.py` 的 `warm_master`: 侧链闪避, 总线压缩, 温暖区提升, 4.6kHz 低通, 软限幅, 首尾淡入淡出, 归一化, 过采样真峰压制 |

合成命令 (在工程根执行):

```
python scripts/music.py 108 100 score.wav "7.2,16.8,26.4,36,50.4,64.8,79.2,91.2,103.2" audio --arrange-file arrange.txt
```

片长不是 108 秒时: 用 `scripts/new_project.py --preset vke --dur <秒>` 重排小节, 把 `arrange.txt` 的意图表按"开头 2 到 3 小节引子, 中段 drive 与 full 交替插 break, 最后 2 到 3 小节 out 加 tail"的节奏增减行数, 行数必须等于 `ceil(DUR / 2.4)`.

## 二, 逐小节意图表 (arrange.txt)

意图名与含义 (与 `scripts/music.py` 的 `INTENT_ROWS` 逐字一致): `blank` 留白, `intro` 引子, `bed` 铺垫, `drive` 推进, `full` 全奏, `break` 抽鼓, `fall` 回落, `rise` 起势, `out` 收束, `tail` 尾音.

`arrange.txt` 已随预设放在同目录, 起工程时拷进工程根. 改意图表要整行改, 别名 `silence` 等价 `blank`, `drop` 等价 `full`.

## 三, 合成后的必做三步 (通用流程阶段 4)

1. 导出音频包络并挑锚点: `python scripts/audio_env.py audio/score.wav --fps 30 --bpm 100 --anchors 6`, 用实测能量变化最大的小节去钉关键句
2. 做拟音轨: `python scripts/sfx.py audio/cues.json audio/sfx.wav --duration 108` (自产音色, 遵循稀疏度与静默纪律)
3. 客观检查: `python scripts/check_audio.py audio/score.wav 100 --engine keyboard` (键盘电子档: 拍点峰值比 1.8, 谱心 600 到 1500Hz)

## 四, 换配乐的三条路

| 路径 | 做法 | 代价 |
|:---:|:---:|:---:|
| 原版经典 BGM (默认) | 按本文件配方直接合成 | 无 |
| 换 `scripts/orchestra.py` 管弦乐 | 同 BPM 与切点, 用 `--arrange-file arrange.txt` 同表 | 重出试听, 重跑 `check_audio.py` (缺省管弦乐档) |
| 用户自备音乐 | 走通用自备音乐路线: `beats.py` 反推拍表, `cut_music.py` 按小节剪, `audio_env.py` 导出包络 | 画面服从用户音乐的拍表, 不再锁定 100 BPM |