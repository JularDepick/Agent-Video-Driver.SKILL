# -*- coding: utf-8 -*-
"""
管弦乐配乐引擎 (推荐默认)

设计目标: 不刺耳, 不单调
  不刺耳: 全部音色基于谐波堆叠而非宽带噪声, 母带压高频补温暖区
  不单调: 旋律用动机加变奏, 力度有起落弧线; 配器取行有两种口径
          1 缺省: 按画面切点分段, 每段取一行配器 (段数超过表行数时在余下九行里循环).
            缺点: 段名与位置脱钩, 音乐结构由画面切点派生, 听感偏背景板
          2 逐小节编曲 (推荐): --arrange 给出一小节一行的意图表, 段落意图与小节位置
            直接绑定, 不再由切点派生. 三条经验都能在表里直接表达:
            前 1 到 2 小节写 blank 留白, 中段写 break 抽掉本小节两拍底鼓再回来,
            末 1 到 2 小节写 tail 做减法只留弦乐与一枚干净尾音

  python orchestra.py <时长秒> <BPM> <输出文件名> [切点逗号分隔] [输出目录]
  python orchestra.py 108 100 score_orch.wav "7.2,16.8,26.4,36,50.4,64.8,79.2,91.2,103.2" audio
  python orchestra.py 288 100 score.wav "12,24,36" audio --sr 24000
  python orchestra.py 288 100 score.wav "12,24,36" audio --chunk 60
  python orchestra.py 16 120 score_arr.wav "8" temp --arrange "blank,intro,bed,drive,break,full,rise,tail"
  python orchestra.py 16 120 score_arr.wav "8" temp --arrange-file plan.txt

位置参数 (前 5 个与旧版完全一致):
  1 时长秒       2 BPM       3 输出文件名 (纯文件名, 不要带目录;
                 目录走第 5 个参数, 写成 audio/score.wav 会拼出 audio/audio/...)
  4 切点逗号分隔  5 输出目录 (缺省 audio)

选项:
  --sr N      采样率覆盖. 低内存机器 (物理内存 4GB 上下) 上全长度 48kHz 多总线会
              OOM, 降到 24000 先合成, 编码阶段再用 ffmpeg -ar 48000 上采样回来;
              对管弦乐可接受. 缺省用 dsp.SR = 48000
  --chunk 秒  分段写盘: 按秒数把时间轴切段, 每段独立合成与母带后落盘, 末尾用
              ffmpeg concat 拼接. 缺省不分段 (整条一次算), 段与段的接缝落在
              切点上时不给 (不给则只在切点处切). 长片加低内存时两者可同用
  --arrange 表   逐小节编曲意图表, 逗号分隔, 一小节一项. 名字见打印出的图例;
                  表长于小节数时报错退出 2 并列出多余的项, 短于小节数时按
                  --arrange-fill 处理 (缺省 loop 循环, 并在打印里说明)
  --arrange-file 文件  同上, 从文件读: 一行一个名字, 允许逗号分隔与 # 注释
  --arrange-fill loop|hold  短表的取舍: loop 循环取用, hold 沿用最后一小节到结尾

给了 --arrange 时切点仍参与力度弧线与切点前的滚镲, 但不再决定配器分段
"""
import argparse
import os
import re
import subprocess
import sys
from collections import namedtuple

import numpy as np

import dsp
from dsp import SR, add, lp_fft, hp_fft, bp_fft, sat, hz, reverb, make_ir, bus_compress, warm_master, write_wav


def _usage(msg):
    """用法错误统一退出码 2, 与 argparse 的错误码一致, 不抛原生崩溃栈"""
    print(msg, file=sys.stderr)
    raise SystemExit(2)


def _parse_args(argv):
    """前 5 个位置参数保持旧口径, 其后接选项; 兼容直接运行与被 import"""
    if "-h" in argv or "--help" in argv:
        print(__doc__)
        raise SystemExit(0)
    ap = argparse.ArgumentParser(add_help=False)
    ap.add_argument("dur", nargs="?", type=float, default=108.0)
    ap.add_argument("bpm", nargs="?", type=float, default=100.0)
    ap.add_argument("outname", nargs="?", default="score_orch.wav")
    ap.add_argument("cuts", nargs="?", default="")
    ap.add_argument("out", nargs="?", default="audio")
    ap.add_argument("--sr", dest="sr", type=int, default=None)
    ap.add_argument("--chunk", dest="chunk", type=float, default=0.0)
    ap.add_argument("--arrange", dest="arrange", default=None,
                    help="逐小节编曲意图表, 逗号分隔, 一小节一项, 例如 "
                         "blank,blank,intro,bed,drive,break,full,rise,out,tail; "
                         "表长于小节数时报错退出 2, 短于小节数时按 --arrange-fill 处理")
    ap.add_argument("--arrange-file", dest="arrange_file", default=None,
                    help="从文件读逐小节编曲意图表: 一行一个名字, 允许逗号分隔与 # 注释; "
                         "与 --arrange 不能同时给出")
    ap.add_argument("--arrange-fill", dest="arrange_fill", default="loop",
                    choices=("loop", "hold"),
                    help="编排表短于小节数时的取舍: loop 按表循环取用 (缺省), "
                         "hold 把最后一小节的名字延续到结尾")
    a, unknown = ap.parse_known_args(argv)
    if unknown:
        _usage("未知参数: %s" % " ".join(unknown))
    if not (a.dur > 0):
        _usage("时长必须为正数, 收到 %g" % a.dur)
    if not (a.bpm > 0):
        _usage("BPM 必须为正数, 收到 %g" % a.bpm)
    if a.sr is not None and not (8000 <= a.sr <= 192000):
        _usage("--sr 应当落在 8000 到 192000 之间, 收到 %d" % a.sr)
    if a.chunk is not None and a.chunk < 0:
        _usage("--chunk 不能为负, 收到 %g" % a.chunk)
    cuts = []
    if a.cuts:
        for tok in a.cuts.split(","):
            tok = tok.strip()
            if not tok:
                continue
            try:
                c = float(tok)
            except ValueError:
                _usage("切点写法不对: %s, 应当是秒数逗号分隔" % tok)
            if not (0.0 <= c <= a.dur):
                _usage("切点 %.3f 超出时长 0 到 %g 秒" % (c, a.dur))
            cuts.append(c)
    a.cuts = cuts
    return a


_A = _parse_args(sys.argv[1:])
DUR = _A.dur
BPM = _A.bpm
OUTNAME = _A.outname
OUT = _A.out
os.makedirs(OUT, exist_ok=True)
BEAT = 60.0 / BPM
BAR = 4 * BEAT
if _A.sr:
    # 低内存路线: 采样率在 import 期被覆盖, 之后所有音色与总线都按它走;
    # dsp 内的 lp_fft/hp_fft/bp_fft/write_wav 读的是 dsp.SR 全局量, 覆盖对它们生效
    dsp.SR = int(_A.sr)
SR = dsp.SR
HERE = os.path.dirname(os.path.abspath(__file__))

if _A.cuts:
    CUTS = list(_A.cuts)
else:
    CUTS = [round(k * BAR, 4) for k in (3, 7, 11, 15, 21, 27, 33, 38, 43)]
CHUNK = float(_A.chunk or 0.0)

rng = np.random.default_rng(20261009)

# ----------------------------------------------------------------- 调性
KEY = 57
CHORDS = [
    (57, [57, 60, 64], 0),
    (53, [53, 57, 60], 1),
    (48, [48, 52, 55], 2),
    (55, [55, 59, 62], 3),
]
SCALE = [KEY + s for s in (0, 2, 3, 5, 7, 8, 10, 12, 14, 15, 17, 19, 20, 22)]


def deg(i):
    """音阶级数转 MIDI 号, 支持越界上下行"""
    while i < 0:
        i += len(SCALE)
    return SCALE[i % len(SCALE)] + 12 * (i // len(SCALE))


# ----------------------------------------------------------------- 音色
def strings(f, dur, amp=1.0, vib=5.2, cutoff=2600, atk=0.30, detune=0.0016):
    """弦乐群: 五路失谐锯齿 + 颤音 + 慢起, 是整套配器的底"""
    n = int(dur * SR)
    tt = np.arange(n) / SR
    out = np.zeros(n)
    for d in (-detune, -detune * 0.4, 0.0, detune * 0.5, detune):
        fd = f * (1 + d) * (1 + 0.0025 * np.sin(2 * np.pi * vib * tt + rng.random() * 6.283))
        ph = 2 * np.pi * np.cumsum(fd) / SR
        out += 2 * ((ph / (2 * np.pi)) % 1.0) - 1.0
    out /= 5.0
    out = lp_fft(out, cutoff, 2)
    env = (1 - np.exp(-tt / atk)) * np.exp(-np.maximum(tt - (dur - 0.5), 0) / 0.45)
    return out * env * amp


def horn(f, dur, amp=1.0, atk=0.10):
    """圆号: 锯齿加共振峰与轻微过载, 用于对位长音"""
    n = int(dur * SR)
    tt = np.arange(n) / SR
    saw = 2 * ((f * tt) % 1.0) - 1
    x = sat(saw * 1.2, 1.2)
    x = lp_fft(x, 1400, 2) + 0.4 * bp_fft(x, 900, 2200)
    env = (1 - np.exp(-tt / atk)) * np.exp(-np.maximum(tt - (dur - 0.35), 0) / 0.35)
    return x * env * amp


def clarinet(f, dur, amp=1.0):
    """单簧管: 只堆奇次谐波, 音色空而暖"""
    n = int(dur * SR)
    tt = np.arange(n) / SR
    x = np.zeros(n)
    for k in range(1, 9, 2):
        if f * k > 8000:
            break
        x += np.sin(2 * np.pi * f * k * tt) / k
    x += bp_fft(rng.standard_normal(n), 2000, 5500) * 0.015
    env = (1 - np.exp(-tt / 0.07)) * np.exp(-np.maximum(tt - (dur - 0.3), 0) / 0.3)
    return x * env * amp * 0.75


def flute(f, dur, amp=1.0):
    """长笛: 正弦加少量二次谐波与气声"""
    n = int(dur * SR)
    tt = np.arange(n) / SR
    x = np.sin(2 * np.pi * f * tt) + 0.18 * np.sin(2 * np.pi * 2 * f * tt)
    x += bp_fft(rng.standard_normal(n), 1500, 4500) * 0.05
    env = (1 - np.exp(-tt / 0.10)) * np.exp(-np.maximum(tt - (dur - 0.4), 0) / 0.4)
    return x * env * amp * 0.8


def harp(f, dur=0.9, amp=1.0):
    """竖琴: 明亮拨弦. 衰减不能长, 超过 1 秒会把琶音糊成声墙并掩掉拍点"""
    n = int(dur * SR)
    tt = np.arange(n) / SR
    x = np.sin(2 * np.pi * f * tt) * np.exp(-tt / 0.42)
    x += 0.50 * np.sin(2 * np.pi * 2 * f * tt) * np.exp(-tt / 0.20)
    x += 0.25 * np.sin(2 * np.pi * 3 * f * tt) * np.exp(-tt / 0.12)
    x += 0.12 * np.sin(2 * np.pi * 4.02 * f * tt) * np.exp(-tt / 0.07)
    env = 1 - np.exp(-tt / 0.003)
    return x * env * amp / 1.9


def pizz(f, dur=0.35, amp=1.0):
    """拨弦低音: 短促有颗粒感, 是管弦乐里最可靠的拍点来源"""
    n = int(dur * SR)
    tt = np.arange(n) / SR
    x = np.sin(2 * np.pi * f * tt) + 0.5 * np.sin(2 * np.pi * 2 * f * tt) + 0.25 * np.sin(2 * np.pi * 3 * f * tt)
    x = bp_fft(x, f * 0.8, 3200)
    env = (1 - np.exp(-tt / 0.002)) * np.exp(-tt / 0.12)
    return x * env * amp / 1.8


def stacc(f, dur=0.22, amp=1.0):
    """弦乐断奏: 短弓, 用来做节奏性固定音型, 让连奏的底子有脉冲"""
    n = int(dur * SR)
    tt = np.arange(n) / SR
    x = np.zeros(n)
    for d in (-0.0012, 0.0, 0.0012):
        fd = f * (1 + d)
        saw = 2 * ((fd * tt) % 1.0) - 1.0
        x += saw
    x /= 3.0
    x = lp_fft(x, 3000, 2)
    env = (1 - np.exp(-tt / 0.008)) * np.exp(-tt / 0.085)
    return x * env * amp / 1.4


def cymbal_swell(dur=2.0, amp=0.30):
    """滚镲渐强: 段落切换前铺一层空气感, 电平必须压低否则刺耳"""
    n = int(dur * SR)
    tt = np.arange(n) / SR
    nz = rng.standard_normal(n)
    out = np.zeros(n)
    steps = 16
    for i in range(steps):
        a, b = i / steps, (i + 1) / steps
        i0, i1 = int(a * n), int(b * n)
        if i1 <= i0:
            continue
        f0 = 1200 + 4200 * a
        out[i0:i1] = bp_fft(nz[i0:i1], f0 * 0.6, min(f0 * 1.5, 9000), 3)
    return out * (tt / dur) ** 2.2 * amp / max(np.max(np.abs(out)), 1e-9)


def timpani(f, dur=1.7, amp=1.0):
    """定音鼓: 低频加五度泛音与噪声击打, 只落在段落头"""
    n = int(dur * SR)
    tt = np.arange(n) / SR
    fd = f * (1 + 0.03 * np.exp(-tt / 0.05))
    ph = 2 * np.pi * np.cumsum(fd) / SR
    x = np.sin(ph) * np.exp(-tt / 0.55)
    x += 0.30 * np.sin(2 * np.pi * 1.5 * f * tt) * np.exp(-tt / 0.30)
    x += bp_fft(rng.standard_normal(n), 180, 1400) * np.exp(-tt / 0.03) * 0.22
    return sat(x * 1.1, 1.1) * amp / 1.4


def choir(f, dur, amp=1.0):
    """人声: 三共振峰, 只在全奏段铺在最底层"""
    n = int(dur * SR)
    tt = np.arange(n) / SR
    out = np.zeros(n)
    for d in (-0.004, 0.0, 0.004):
        out += np.sin(2 * np.pi * f * (1 + d) * tt + rng.random() * 6.283)
    out /= 3.0
    form = lp_fft(out, 900, 2) + 0.6 * bp_fft(out, 900, 1400) + 0.3 * bp_fft(out, 2400, 3200)
    env = (1 - np.exp(-tt / 0.5)) * np.exp(-np.maximum(tt - (dur - 0.6), 0) / 0.6)
    return form * env * amp


# ----------------------------------------------------------------- 旋律动机
# (小节内偏移, 拍, 音阶级数, 时值拍数)
MOTIF_A = [(0, 0.0, 7, 1.0), (0, 1.0, 5, 0.5), (0, 1.5, 4, 0.5), (0, 2.0, 5, 2.0),
           (1, 0.0, 4, 1.0), (1, 1.0, 2, 1.0), (1, 2.0, 0, 2.0),
           (2, 0.0, 2, 1.0), (2, 1.0, 4, 0.5), (2, 1.5, 5, 0.5), (2, 2.0, 7, 2.0),
           (3, 0.0, 9, 1.0), (3, 1.0, 7, 1.0), (3, 2.0, 5, 2.0)]
MOTIF_B = [(0, 0.0, 9, 1.5), (0, 1.5, 7, 0.5), (0, 2.0, 9, 1.0), (0, 3.0, 11, 1.0),
           (1, 0.0, 12, 2.0), (1, 2.0, 9, 2.0),
           (2, 0.0, 7, 1.0), (2, 1.0, 9, 1.0), (2, 2.0, 7, 1.0), (2, 3.0, 5, 1.0),
           (3, 0.0, 4, 2.0), (3, 2.0, 2, 2.0)]


def phrase_motif(kind, shift):
    src = MOTIF_B if kind == "B" else MOTIF_A
    return [(b, beat, d + shift, dur) for (b, beat, d, dur) in src]


# 每 4 小节一个乐句, 循环取用, 避免整片重复同一句
PHRASE_PLAN = ["A", "A", "B", "A", "A", "B", "A", "A", "B", "A", "A"]
PHRASE_SHIFT = [0, 0, 0, -1, 0, 0, 1, 0, 0, -1, 0]
ARP = [(0, 1, 2, 3), (0, 1, 2, 3, 2, 1), (0, 2, 1, 3), (3, 2, 1, 0)]

# ----------------------------------------------------------------- 配器表
# 每项: 弦乐, 竖琴, 主奏, 对位, 拨弦, 定音鼓, 人声, 音区偏移, 力度
SECTIONS = [
    (1.0, 1.0, None, None, 0.0, 0.0, 0.0, 0, 0.62),
    (1.0, 1.0, "flute", None, 0.8, 0.0, 0.0, 0, 0.74),
    (1.0, 0.9, "clarinet", "flute", 0.9, 0.35, 0.0, 0, 0.82),
    (1.0, 1.0, "horn", None, 0.5, 0.0, 0.35, 0, 0.70),
    (1.0, 1.0, "clarinet", "horn", 1.0, 0.7, 0.0, 0, 0.92),
    (1.0, 1.0, "clarinet", "horn", 1.0, 0.7, 0.55, 12, 1.00),
    (1.0, 1.0, "flute", None, 0.6, 0.0, 0.0, 0, 0.72),
    (1.0, 1.0, "clarinet", "flute", 1.0, 0.5, 0.30, 0, 0.88),
    (1.0, 1.0, "clarinet", "horn", 1.0, 0.8, 0.65, 12, 1.00),
    # 末行旧版的拨弦是 0.0: 落入这一行的段落完全没有节奏层, 补到 0.7
    (1.0, 1.0, "horn", None, 0.7, 0.6, 0.7, 0, 0.66),
]


def seg_bounds():
    """
    整片的分段边界秒: 0, 各切点, 片长

    切点数量不足表行数时, 把最长的段继续对半切开直到段数够用; 没有这一步, 长片后半段会
    全部落在同一行上, 又回到"后段没有节奏层"的老问题
    """
    cuts = sorted({round(c, 4) for c in CUTS if 0.0 < c < DUR})
    bounds = [0.0] + cuts + [float(DUR)]
    guard = 0
    while len(bounds) - 1 < len(SECTIONS) and guard < 64:
        guard += 1
        k = max(range(len(bounds) - 1), key=lambda i: bounds[i + 1] - bounds[i])
        mid = round((bounds[k] + bounds[k + 1]) / 2.0, 4)
        if mid <= bounds[k] or mid >= bounds[k + 1]:
            break
        bounds.insert(k + 1, mid)
    return bounds


SEG_BOUNDS = seg_bounds()


def seg_of_time(t):
    """时间 t 落在第几段; 段边界只来自 SEG_BOUNDS, 不要在这里另算一套"""
    for i in range(len(SEG_BOUNDS) - 1):
        if SEG_BOUNDS[i] <= t < SEG_BOUNDS[i + 1]:
            return i
    return len(SEG_BOUNDS) - 2


def row_of_seg(seg):
    """第 seg 段取配器表第几行: 第 0 段固定引子行, 其余各段在余下的行里循环"""
    if seg <= 0:
        return 0
    rest = max(1, len(SECTIONS) - 1)
    return 1 + (seg - 1) % rest


def legacy_row_index(bar_i):
    """按切点分段取配器行号: 旧口径, 不给 --arrange 时行为与改造前逐样本一致"""
    return row_of_seg(seg_of_time(bar_i * BAR))


def section_of(bar_i):
    """
    按切点分段取配器行 (旧口径, 返回 9 元组)

    旧版按固定小节号查表, 表只有十行且末行区间是 (43, 999), 第 43 小节之后全部落到末行,
    而末行的拨弦系数是 0; 480 秒的片有 200 小节, 于是后 78% 的段落没有节奏层
    (实测折叠包络起伏只有 0.18, 判据是大于 0.35)
    """
    return SECTIONS[legacy_row_index(bar_i)]


# ----------------------------------------------------------------- 逐小节编曲表
# 一小节一行: 意图名 -> 配器行, 让段落意图与小节位置绑定, 而不是由画面切点派生
# 行字段: 弦乐, 竖琴, 主奏, 对位, 拨弦, 定音鼓, 人声, 音区偏移, 力度, 底鼓拍号, 尾音标记
Row = namedtuple("Row", "s_str s_harp lead cnt s_pizz s_timp s_choir oct_shift dyn kick bell")


def legacy_row(t):
    """旧配器行 (9 元组) 补上底鼓拍号与尾音标记: 有鼓的旧行只在第 0 拍落鼓, 音量口径不变"""
    return Row(t[0], t[1], t[2], t[3], t[4], t[5], t[6], t[7], t[8],
               (0,) if t[5] > 0 else (), False)


LEGACY_ROWS = [legacy_row(t) for t in SECTIONS]

# 每项: 配器行, 中文名, 打印用的语义备注
# blank 满足"前 1 到 2 小节留白", break 满足"中段抽掉底鼓两拍再回来", tail 满足"减法留干净尾音"
INTENT_ROWS = {
    "blank": (Row(0.0, 0.0, None, None, 0.00, 0.0, 0.00, 0, 0.00, (), False),
              "留白", "不落任何乐器声部 (转场滚镲与力度弧线仍按切点走)"),
    "intro": (Row(1.0, 1.0, None, None, 0.00, 0.0, 0.00, 0, 0.62, (), False),
              "引子", "只有弦乐底与竖琴, 没有节奏层"),
    "bed": (Row(1.0, 1.0, None, None, 0.30, 0.0, 0.00, 0, 0.60, (), False),
            "铺垫", "引子上加轻拨弦, 仍不出主奏"),
    "drive": (Row(1.0, 1.0, "clarinet", None, 0.85, 0.8, 0.00, 0, 0.80, (0, 2), False),
              "推进", "主奏进场, 底鼓落 0 与 2 两拍"),
    "full": (Row(1.0, 1.0, "clarinet", "horn", 1.00, 0.9, 0.60, 12, 1.00, (0, 2), False),
             "全奏", "最满的一行, 人声进场且主奏上抬八度"),
    "break": (Row(1.0, 1.0, "clarinet", None, 0.30, 0.0, 0.00, 0, 0.68, (), False),
              "抽鼓", "相对 drive/full 的两拍底鼓, 本小节底鼓全抽, 下一小节再回来"),
    "fall": (Row(1.0, 1.0, "flute", None, 0.45, 0.0, 0.00, 0, 0.62, (), False),
             "回落", "换长笛, 力度收一档"),
    "rise": (Row(1.0, 1.0, "horn", None, 0.70, 0.6, 0.00, 0, 0.78, (0,), False),
             "起势", "圆号加定音鼓, 给下一小节铺路"),
    "out": (Row(1.0, 1.0, "horn", None, 0.70, 0.6, 0.70, 0, 0.66, (0,), False),
            "收束", "成型的结束句, 有鼓有人声但力度收回"),
    "tail": (Row(1.0, 0.0, None, None, 0.00, 0.0, 0.00, 0, 0.42, (), True),
             "尾音", "做减法: 只留弦乐与一枚干净尾音"),
}

INTENT_ALIAS = {"silence": "blank", "drop": "full"}

NBARS = max(1, int(-(-DUR // BAR)))


def fail(msg):
    """编排表的口径错误统一走退出码 2, 与 argparse 的错误码一致"""
    print(msg, file=sys.stderr)
    raise SystemExit(2)


def split_names(text):
    """逗号分隔的意图名转成规范名: 去空白, 转小写, 丢掉空项"""
    return [x.strip().lower() for x in text.split(",") if x.strip()]


def names_from_file(path):
    """编排表文件: 一行一个名字, 允许逗号分隔; # 起整行或行尾注释"""
    if not os.path.isfile(path):
        fail("编排表文件不存在: %s" % path)
    names = []
    with open(path, "r", encoding="utf-8-sig", errors="replace") as f:
        for line in f:
            names.extend(split_names(line.split("#", 1)[0]))
    return names


def load_arrange(a):
    """解析 --arrange / --arrange-file: 名字与长度都在这里校验完, 不合法即退出 2"""
    if not a.arrange and not a.arrange_file:
        return None
    if a.arrange and a.arrange_file:
        fail("--arrange 与 --arrange-file 不能同时给出")
    names = names_from_file(a.arrange_file) if a.arrange_file else split_names(a.arrange)
    if not names:
        fail("编排表为空: 至少要有一个意图名")
    bad = sorted({n for n in names if n not in INTENT_ROWS and n not in INTENT_ALIAS})
    if bad:
        fail("未知意图名: %s\n可用名: %s"
             % (", ".join(bad), ", ".join(sorted(INTENT_ROWS))))
    names = [INTENT_ALIAS.get(n, n) for n in names]
    if len(names) > NBARS:
        extra = names[NBARS:]
        fail("编排表 %d 项多于小节数 %d (%.2f 秒 / %.1f BPM, 每小节 %.2f 秒), "
             "多余的 %d 项: %s"
             % (len(names), NBARS, DUR, BPM, BAR, len(extra), ", ".join(extra)))
    return names


FILL = _A.arrange_fill
ARRANGE_NAMES = load_arrange(_A)
ARRANGE_PLAN = None if ARRANGE_NAMES is None else [INTENT_ROWS[n][0] for n in ARRANGE_NAMES]


def arrange_index(bar_i):
    """
    第 bar_i 小节取编排表第几项

    表短于小节数时按 FILL 处理: loop 循环取用 (会把收束与尾音搬到中段, 打印里明确提示),
    hold 把最后一小节的名字延续到结尾
    """
    n = len(ARRANGE_NAMES)
    if bar_i < n:
        return bar_i
    if FILL == "loop":
        return bar_i % n
    return n - 1


def intent_of_bar(bar_i):
    """第 bar_i 小节的意图名, 已解析别名"""
    return ARRANGE_NAMES[arrange_index(bar_i)]


def row_of_bar(bar_i):
    """第 bar_i 小节的配器行: 有编排表按表取, 没有则按切点分段取 (旧口径)"""
    if ARRANGE_PLAN is not None:
        return ARRANGE_PLAN[arrange_index(bar_i)]
    return LEGACY_ROWS[legacy_row_index(bar_i)]


def print_arrange_plan():
    """编排表总览: 表长与填充取舍, 名字图例, 以及段界落在哪些小节; 逐小节明细在渲染里打"""
    if ARRANGE_PLAN is None:
        return
    print("编曲表: %d 小节 (每小节 %.2f 秒, %.2f 秒 / %.1f BPM), 表 %d 项%s"
          % (NBARS, BAR, DUR, BPM, len(ARRANGE_NAMES),
             ", 一小节一对一" if len(ARRANGE_NAMES) == NBARS else ", 填充口径 %s" % FILL))
    if len(ARRANGE_NAMES) < NBARS:
        # 短表的取舍必须在打印里说清选了哪种, 且 loop 会把结尾的收束与尾音提前搬到中段
        if FILL == "loop":
            print("提示: 表 %d 项短于 %d 小节, 采用 loop 循环: 第 %d 项 \"%s\" 之后回到第 0 项, "
                  "收束与尾音会在中段重复出现; 要位置绑定就把表写到 %d 项, "
                  "或改用 --arrange-fill hold"
                  % (len(ARRANGE_NAMES), NBARS, len(ARRANGE_NAMES) - 1,
                     INTENT_ROWS[ARRANGE_NAMES[-1]][1], NBARS))
        else:
            print("提示: 表 %d 项短于 %d 小节, 采用 hold 延续: 第 %d 到 %d 小节沿用最后一小节 \"%s\""
                  % (len(ARRANGE_NAMES), NBARS, len(ARRANGE_NAMES), NBARS - 1,
                     INTENT_ROWS[ARRANGE_NAMES[-1]][1]))
    print("意图名图例: " + " | ".join(
        "%s %s (%s)" % (n, INTENT_ROWS[n][1], INTENT_ROWS[n][2]) for n in INTENT_ROWS))
    print("别名: " + " | ".join("%s -> %s" % (k, v) for k, v in sorted(INTENT_ALIAS.items())))
    print("段界(小节号 起-止 / 意图 / 小节数):")
    i = 0
    while i < NBARS:
        name = intent_of_bar(i)
        j = i
        while j + 1 < NBARS and intent_of_bar(j + 1) == name:
            j += 1
        print("  小节 %03d-%03d  %s(%-8s) %d 小节" % (i, j, INTENT_ROWS[name][1], name, j - i + 1))
        i = j + 1


def print_bar_row(bar_i, name, r, t0):
    """逐小节明细: 意图名与它实际用到的配器, 让 Agent 不靠总数就能核对位置与配器"""
    kick = ",".join(str(b) for b in r.kick) if r.kick else "无"
    harp = "有" if r.s_harp > 0 else ("尾音" if r.bell else "无")
    print("  小节 %03d  %7.2f 秒  意图 %s(%-8s) 弦乐 %.2f 竖琴 %-4s 主奏 %-9s 对位 %-9s"
          " 拨弦 %.2f 底鼓 %-5s 人声 %.2f 音区 %+d 力度 %.2f"
          % (bar_i, t0, INTENT_ROWS[name][1], name, r.s_str, harp, r.lead or "无",
             r.cnt or "无", r.s_pizz, kick, r.s_choir, r.oct_shift, r.dyn))


print_arrange_plan()


def main():
    if CHUNK > 0:
        render_chunked()
        return
    st, _ = master_segment(render_raw(0.0, DUR), 0.0, DUR, normalize=True)
    path = os.path.join(OUT, OUTNAME)
    shape = write_wav(path, st)
    print("wrote", path, shape, "peak %.2f dBFS  true peak %.2f dBTP%s"
          % (_LAST_REPORT["peak_db"], _LAST_REPORT["true_peak_db"],
             "" if _LAST_REPORT["true_peak_ok"] else "  [真峰未压住]"))


def render_chunked():
    """
    分段写盘: 每段独立合成, 共用整片增益后落盘, 末尾用 ffmpeg concat 拼接

    切段边界优先落在切点上 (切点两侧的力度弧线与滚镲各归各段, 不会截半), 段太长时
    按 CHUNK 再细分; 段与段是不同 ffmpeg 进程的输出, 采样率与声道一致, 拼接无损.
    各段不再按自身峰值独立归一化: 先扫一遍取整片最大峰值, 再用同一增益回抬, 段界
    不出现电平阶跃. 两处分段特有差异是这条低内存路线的代价, 文档要向用户写明:
    1 跨段长音 (BAR+0.8 的弦乐, BAR+1.6 的合唱) 在段界被截断, 段尾的衰减尾巴丢了
    2 rng 序列按段重新消费, 噪声层与颤音相位与整条路线不同 (听感等价, 样本不一致)
    """
    edges = [0.0]
    for cu in CUTS:
        if edges[0] < cu < DUR:
            edges.append(cu)
    edges.append(DUR)
    # 仍超过 CHUNK 的段再均分
    final = []
    for a, b in zip(edges[:-1], edges[1:]):
        span = b - a
        k = max(1, int(-(-span // CHUNK)))
        for j in range(k):
            final.append((a + span * j / k, a + span * (j + 1) / k))
    print("分段写盘: %d 段" % len(final))
    # 第一遍: 只取各段原始峰值, 算整片共用增益, 不在此归一化
    global_peak = 0.0
    for a, b in final:
        seg = render_raw(a, b)
        global_peak = max(global_peak, float(np.max(np.abs(seg))))
    common_gain = min(1.0, 0.95 / max(global_peak, 1e-9))
    # 不用 tempfile.mkdtemp: 它建出的目录在部分沙箱下拒绝写入文件, 用确定性目录更稳
    tmpdir = os.path.join(OUT, "_chunks")
    if os.path.isdir(tmpdir):
        for p in os.listdir(tmpdir):
            try:
                os.remove(os.path.join(tmpdir, p))
            except OSError:
                pass
    else:
        os.makedirs(tmpdir)
    parts = []
    try:
        for i, (a, b) in enumerate(final):
            st, _ = master_segment(render_raw(a, b), a, b,
                                   normalize=False, gain=common_gain)
            part = os.path.join(tmpdir, "part_%03d.wav" % i)
            write_wav(part, st)
            parts.append(part)
            print("  段 %d/%d  %.2f 到 %.2f 秒  已落盘" % (i + 1, len(final), a, b),
                  flush=True)
        # 拼接: 列表只写 basename, 与分段文件同目录解析
        lst = os.path.join(tmpdir, "list.txt")
        with open(lst, "w", encoding="ascii") as f:
            for p in parts:
                f.write("file '%s'\n" % os.path.basename(p))
        out_path = os.path.join(OUT, OUTNAME)
        code = subprocess.run(["ffmpeg", "-y", "-v", "error", "-f", "concat",
                               "-safe", "0", "-i", lst, out_path]).returncode
        if code != 0:
            print("ffmpeg 拼接失败, 分段保留在 %s" % tmpdir)
            raise SystemExit(code)
        lufs = _ffmpeg_lufs(out_path)
        if lufs is None:
            print("提示: 分段成片响度没量到, 跳过整体响度校准")
        else:
            delta = -15.0 - lufs
            if abs(delta) > 0.15:
                tmp_out = out_path + ".lufs.wav"
                if delta > 0:
                    af = "volume=%.2fdB,alimiter=limit=0.8913:level=false" % delta
                else:
                    af = "volume=%.2fdB" % delta
                rc = subprocess.run(["ffmpeg", "-y", "-v", "error", "-i", out_path,
                                     "-af", af, "-c:a", "pcm_s16le", tmp_out]).returncode
                if rc == 0:
                    os.replace(tmp_out, out_path)
                    print("  分段拼接后整体响度 %.1f LUFS -> 校准 %+.2f dB" % (lufs, delta))
                else:
                    print("  提示: 分段拼接后整体响度校准失败, 保留原电平 %.1f LUFS" % lufs)
        print("wrote", out_path, "(%d 段拼接, 段临时目录 %s)" % (len(parts), tmpdir))
    finally:
        if os.path.isdir(tmpdir):
            for p in os.listdir(tmpdir):
                try:
                    os.remove(os.path.join(tmpdir, p))
                except OSError:
                    pass
            try:
                os.rmdir(tmpdir)
            except OSError:
                print("提示: 段临时目录没有清掉: %s (不影响成片)" % tmpdir)


_LAST_REPORT = {"peak_db": 0.0, "true_peak_db": 0.0, "true_peak_ok": True}


def render_raw(seg_a, seg_b):
    """
    合成 [seg_a, seg_b) 一段的原始总线 (压缩之后, 母带归一化之前)

    时间参数全部用绝对秒; 母带链由 master_segment 统一负责, 整条与分段共用同一份
    增益口径, 分段不再各自归一化, 保证段界不出现电平阶跃
    """
    seg_n = int(round((seg_b - seg_a) * SR))
    strings_b = np.zeros(seg_n)
    harp_b = np.zeros(seg_n)
    lead_b = np.zeros(seg_n)
    cnt_b = np.zeros(seg_n)
    low_b = np.zeros(seg_n)
    perc_b = np.zeros(seg_n)
    air_b = np.zeros(seg_n)

    bar_first = int(seg_a / BAR)
    bar_last = int(-(-seg_b // BAR))
    nbars = bar_last - bar_first
    # 打印每段的配器取行, 与"每段起止帧必须核对"同理: 全片落在一行上就是没有层次
    # 有编排表时配器不再按段取, 该打印换成逐小节明细, 由 print_bar_row 负责
    if ARRANGE_PLAN is None:
        print("配器分段: %d 段, 表 %d 行, 第 0 段引子, 其余循环取用"
              % (len(SEG_BOUNDS) - 1, len(SECTIONS)))
        for i in range(len(SEG_BOUNDS) - 1):
            row = row_of_seg(i)
            s = SECTIONS[row]
            print("  段 %02d  %.2f 到 %.2f 秒  表行 %02d  主奏 %-9s 拨弦 %.1f 定音鼓 %.1f 力度 %.2f"
                  % (i, SEG_BOUNDS[i], SEG_BOUNDS[i + 1], row, s[2] or "无", s[4], s[5], s[8]))
    for bi in range(nbars):
        bar_i = bar_first + bi
        t0 = bar_i * BAR
        root, tones, ci = CHORDS[bar_i % 4]
        r = row_of_bar(bar_i)
        s_str, s_harp, lead = r.s_str, r.s_harp, r.lead
        cnt, s_pizz, s_timp = r.cnt, r.s_pizz, r.s_timp
        s_choir, oct_shift, dyn = r.s_choir, r.oct_shift, r.dyn
        if ARRANGE_PLAN is not None:
            print_bar_row(bar_i, intent_of_bar(bar_i), r, t0)

        if s_str > 0:
            # 弦乐是持续层, 电平必须压在节奏层之下: 实测 0.16 时弦乐群 RMS 0.061 而拨弦加
            # 打击只有 0.125, 持续层盖住拍点, 拍上/拍间能量比只有 1.14; 压到 0.12 后回升
            for k, semi in enumerate(tones):
                f = hz(semi - 12 + (12 if k == 0 else 0))
                add(strings_b, strings(f, BAR + 0.8, 0.12 * s_str * dyn), t0 - seg_a)
            add(strings_b, strings(hz(tones[0] + 12), BAR + 0.8, 0.07 * s_str * dyn), t0 - seg_a)

        if s_harp > 0:
            pat = ARP[(bar_i // 4) % len(ARP)]
            for k in range(8):
                idx = pat[k % len(pat)]
                semi = tones[idx % len(tones)] + (12 if idx >= len(tones) else 0) + (12 if k >= 4 else 0)
                # 拍间那一格量的是反拍八分音符, 它与拍上的电平差决定拍点峰值比
                amp = 0.22 if k % 2 == 0 else 0.04
                add(harp_b, harp(hz(semi), 0.9, amp * s_harp * dyn), t0 + k * BEAT * 0.5 - seg_a)

        if r.bell:
            # 尾音: 只在小节头落一枚竖琴单音, 与 tail 行的减法配器一起构成干净收束
            add(harp_b, harp(hz(tones[0] + 12), 1.6, 0.26 * dyn), t0 - seg_a)

        if lead:
            ph = (bar_i // 4) % len(PHRASE_PLAN)
            kind = PHRASE_PLAN[ph]
            shift = PHRASE_SHIFT[ph]
            for (bo, beat, d, dur) in phrase_motif(kind, shift):
                if bo != bar_i % 4:
                    continue
                f = hz(deg(d) + oct_shift)
                voice = {"flute": flute, "clarinet": clarinet, "horn": horn}[lead]
                add(lead_b, voice(f, dur * BEAT + 0.35, 0.17 * dyn), t0 + beat * BEAT - seg_a)

        if cnt and bar_i % 2 == 0:
            # 对位必须稀疏. 每小节都奏长音会变成连续声墙, 把拍点整个掩掉
            for k, semi in enumerate(tones[1:]):
                voice = {"flute": flute, "horn": horn, "clarinet": clarinet}[cnt]
                f = hz(semi - 12 + (12 if k else 0))
                add(cnt_b, voice(f, 1.6 * BEAT, 0.09 * dyn), t0 + k * 2 * BEAT - seg_a)

        if s_pizz > 0:
            # 四个拍点都落拨弦, 1 与 3 拍加重, 这是全片节奏的地基
            for k, beat in enumerate((0.0, 1.0, 2.0, 3.0)):
                amp = 1.05 if k in (0, 2) else 0.60
                # 低音不要沉到 A1, 小喇叭听不到拍点. 拨弦落在 110 到 220Hz 区间最稳
                semi = root - 12 if k in (0, 2) else root
                # 衰减 0.40 秒时, 尾巴会一直盖到拍间量测窗 (拍后 0.3 秒), 拍点峰值比被拉低
                add(low_b, pizz(hz(semi), 0.32, amp * s_pizz * dyn), t0 + beat * BEAT - seg_a)
            # 弦乐断奏固定音型铺八分音符, 拍上重音
            for k in range(8):
                semi = tones[0] if k % 2 == 0 else tones[2]
                amp = 0.55 if k % 2 == 0 else 0.10
                add(low_b, stacc(hz(semi - 12), 0.22, amp * s_pizz * dyn), t0 + k * BEAT * 0.5 - seg_a)

        if s_timp > 0:
            # 底鼓按行里的拍号落: 旧行的拍号固定是 (0,), 只在小节头落, 音量与改造前一致;
            # 编排表里的 drive/full 落 0 与 2 两拍, break 行拍号为空即"抽掉这两拍底鼓"
            for beat in r.kick:
                # 第 0 拍给全长衰减, 其余拍压短, 免得两拍鼓尾在 4/4 小节里叠成糊
                dur_k = 1.7 if beat == 0 else 1.0
                amp_k = 0.70 if beat == 0 else 0.49
                add(perc_b, timpani(hz(root - 12), dur_k, amp_k * s_timp * dyn),
                    t0 + beat * BEAT - seg_a)

        if s_choir > 0:
            for semi in tones:
                add(air_b, choir(hz(semi), BAR + 1.6, 0.09 * s_choir * dyn), t0 - seg_a)

    # 滚镲渐强: 每个切点前铺 2 秒, 让转场有呼吸
    # 起铺点落在段首之前的切点仍要铺: add 会把段首之前的部分自动截掉, 窗口可见段照常进入
    for cu in CUTS:
        if cu > 2.0 and seg_a < cu <= seg_b:
            add(perc_b, cymbal_swell(2.0, 0.20), cu - 2.0 - seg_a)

    # 力度弧线: 每个切点前 2.4 秒渐强, 切点后回落, 制造呼吸 (全程用绝对秒, 再平移到段内)
    # 切点在本段之前时弧线整体不可见 (i1 被 min 夹到 0), 此时必须整条跳过,
    # 否则 i1 等于 i2 而 i2 窗口还在, linspace 长度对不上会广播报错.
    # 切点恰好是本段段首时仍要画切点后的 0.9 秒回落窗: 分段边界常取切点,
    # 不画的话回落窗整条丢失, 分段产物与整条在切点后电平不一致
    dyn_env = np.ones(seg_n)
    for cu in CUTS:
        if cu < seg_a or cu > seg_b:
            continue
        i0 = max(0, int(round((max(cu - 2.4, seg_a) - seg_a) * SR)))
        i1 = min(seg_n, int(round((cu - seg_a) * SR)))
        if i1 > i0:
            dyn_env[i0:i1] *= np.linspace(0.86, 1.0, i1 - i0)
        i2 = min(seg_n, i1 + int(0.9 * SR))
        if i2 > i1:
            dyn_env[i1:i2] *= np.linspace(0.88, 1.0, i2 - i1)
    for bus in (strings_b, harp_b, lead_b, cnt_b, low_b, perc_b, air_b):
        bus *= dyn_env

    # 空气层: 极低电平的宽带噪声, 模拟演奏厅的空气与弓弦摩擦, 让弦乐不闷
    # 电平直接决定谱心: 持续层压低之后谱心会掉到 300Hz 以下, 这一层是把它抬回窗口的手段
    air_noise = bp_fft(rng.standard_normal(seg_n), 1800, 9000, 2) * 0.014 * dyn_env

    if os.environ.get("ORCH_DEBUG"):
        for nm, b in (("strings", strings_b), ("harp", harp_b), ("lead", lead_b),
                      ("cnt", cnt_b), ("low", low_b), ("perc", perc_b), ("air", air_b)):
            print("bus %-8s peak %.4f rms %.4f" % (nm, float(np.abs(b).max()),
                                                   float(np.sqrt((b ** 2).mean()))), flush=True)

    # 混响: 弦乐与人声多给, 打击少给, IR 必须低通
    ir = make_ir(2.4, 0.8, 2300, 3, rng)
    strings_r = reverb(strings_b, ir, 0.50)
    harp_r = reverb(harp_b, ir, 0.24)
    lead_r = reverb(lead_b, ir, 0.40)
    cnt_r = reverb(cnt_b, ir, 0.45)
    air_r = reverb(air_b, ir, 0.55)
    low_r = reverb(low_b, ir, 0.10)
    perc_r = reverb(perc_b, ir, 0.22)
    # 混响湿声长度为干声加 IR 减一, 空气层也要补到同一长度, 否则左右总线广播报错
    wet_n = len(strings_r)
    if len(air_noise) < wet_n:
        air_noise = np.concatenate([air_noise, np.zeros(wet_n - len(air_noise))])

    # 声场: 弦乐宽, 主奏居中偏右, 对位居左
    def spread(x, d):
        l, r = x.copy(), x.copy()
        k = int(d * SR)
        if k > 0:
            l[k:] = x[:-k]
            r[:-k] = x[k:]
        return l, r

    sl, sr = spread(strings_r, 0.014)
    hl, hr = spread(harp_r, 0.008)
    ll, lr = spread(lead_r, 0.004)
    cl, cr = spread(cnt_r, 0.009)
    al, ar = spread(air_r, 0.016)

    left = 0.55 * (sl + strings_r) + 0.5 * (hl + harp_r) + 0.85 * ll + 0.7 * cl + low_r + perc_r + 0.5 * (al + air_r) + air_noise
    right = 0.55 * (sr + strings_r) + 0.5 * (hr + harp_r) + 0.85 * lr + 0.7 * cr + low_r + perc_r + 0.5 * (ar + air_r) + air_noise

    st = np.stack([left, right])
    # 时间常数必须远大于打击瞬态, 否则压缩器会把拍点压平, 卡点全毁
    st = bus_compress(st, thr=0.22, power=0.50, tau=0.45)
    return st


def _ffmpeg_lufs(path):
    """分段拼接后的整片集成响度, 用 ffmpeg ebur128 量, 不整段读入内存"""
    p = subprocess.run(["ffmpeg", "-hide_banner", "-nostats", "-i", path,
                        "-af", "ebur128=peak=true", "-f", "null", "-"],
                       capture_output=True, text=True, encoding="utf-8", errors="replace")
    if p.returncode != 0:
        return None
    tail = (p.stderr or "").split("Summary:")[-1]
    m = re.search(r"I:\s*(-?\d+(?:\.\d+)?)\s*LUFS", tail)
    return float(m.group(1)) if m else None


def master_segment(st, seg_a, seg_b, normalize=True, gain=1.0):
    """
    母带链: 滤波 -> 软限幅 -> 淡入淡出 -> (归一化 -> 过采样真峰压制)

    整条路线 normalize=True, 走完整归一化与真峰压制; 分段路线 normalize=False,
    各段共用整片增益 gain, 不再各自按自身峰值归一化, 避免段界电平阶跃.
    分段时淡入淡出只发生在整条片的首段与末段, 中间段不加.
    """
    fade_in = 1.0 if seg_a <= 0.0 else 0.0
    fade_out = 2.4 if seg_b >= DUR - 1e-6 else 0.0
    st, mrep = warm_master(st, dur=seg_b - seg_a, fade_in=fade_in, fade_out=fade_out,
                           warm=0.42, cut1_amt=0.28, cut2_amt=0.22, lpf=6000,
                           true_peak=-1.0, do_normalize=normalize, pre_gain=gain)
    _LAST_REPORT.update(mrep)
    return st, mrep


if __name__ == "__main__":
    main()
