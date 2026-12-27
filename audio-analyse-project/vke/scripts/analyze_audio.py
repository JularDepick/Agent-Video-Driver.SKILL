#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""we-never.mp3 drum and rhythm analysis script.

用法: 在 vke 音频分析工程根目录执行 python3 scripts/analyze_audio.py
依赖: ffmpeg, numpy, scipy, matplotlib
输出: analysis/beats.csv, analysis/drum_hits.csv, analysis/segments.json,
      analysis/summary.json, analysis/bar_features.csv, analysis/figures/*.png
"""

import json
import os
import re
import subprocess
import sys
from collections import Counter
from pathlib import Path

import numpy as np
from scipy import ndimage, signal

ROOT = Path(__file__).resolve().parent.parent
HERE = Path(__file__).resolve().parent
for shared in (HERE.parents[1] / "scripts", HERE / "shared"):
    if (shared / "audio_io.py").is_file():
        sys.path.insert(0, str(shared))
        break

from audio_features import band_sum, db_power as db, mel_onset_strength, spectral_flux_band, stft_magnitude  # noqa: E402
from audio_io import decode_wav, read_wav_mono, resolve_preset_bgm  # noqa: E402
from beat_grid import circular_grid_fit  # noqa: E402

PRESET = "vke"
BGM_NAME = "we-never.mp3"
MP3 = resolve_preset_bgm(ROOT, PRESET, BGM_NAME, env_var="BGM_SRC")
MP3_LABEL = f"agent-video-driver/templates/{PRESET}/bgm/{BGM_NAME}"
OUT = ROOT / "analysis"
FIG = OUT / "figures"
TMP = ROOT / "temp"
os.makedirs(FIG, exist_ok=True)
os.makedirs(TMP, exist_ok=True)

SR = 44100
N_FFT = 2048
HOP = 256


def decode():
    # Decode the canonical template BGM to 44.1 kHz mono 16-bit WAV for analysis.
    dst = TMP / "we-never-44k-mono.wav"
    decode_wav(MP3, dst, sr=SR, channels=1)
    return read_wav_mono(dst)


def measure_loudness(src):
    """用 ffmpeg ebur128=peak=true 实测集成响度, LRA 与真峰; 取不到 ffmpeg 或解析失败时返回 None.

    不允许在此写死响度数值: 未测量成功就把字段置空, 并在 note 里说明, 不再标注「由 ebur128 测量」.
    """
    cmd = ["ffmpeg", "-hide_banner", "-i", str(src),
           "-filter_complex", "ebur128=peak=true", "-f", "null", "-"]
    try:
        proc = subprocess.run(cmd, capture_output=True, text=True, check=False)
    except (FileNotFoundError, OSError):
        return None
    text = proc.stderr or ""
    # 只取 Summary 汇总段; 逐帧行的 I/LRA 会随起音波动, 取首帧会把静音段误当终值
    summary = text.split("Summary:")[-1]
    def grab(pat):
        m = re.search(pat, summary)
        return float(m.group(1)) if m else None
    integrated = grab(r"I:\s*(-?\d+(?:\.\d+)?)\s*LUFS")
    lra = grab(r"LRA:\s*(-?\d+(?:\.\d+)?)\s*LU")
    peak = grab(r"Peak:\s*(-?\d+(?:\.\d+)?)\s*dBFS")
    if integrated is None or lra is None or peak is None:
        return None
    return {
        "integrated_lufs": round(integrated, 1),
        "lra_lu": round(lra, 1),
        "true_peak_dbfs": round(peak, 1),
        "source": "ffmpeg ebur128=peak=true",
    }


def stft(x, n_fft=N_FFT, hop=HOP):
    f, t, S = stft_magnitude(x, SR, n_fft=n_fft, hop=hop, nfft=n_fft)
    return f, t, S


def main():
    sr, x = decode()
    dur = len(x) / sr
    f, t, Z = stft(x)
    P = np.abs(Z) ** 2
    frame_rate = sr / HOP

    # 1. Mel 谱通量 -> 起音包络
    onset, flux = mel_onset_strength(np.abs(Z), sr, HOP, n_fft=N_FFT, n_mels=128, baseline_s=0.2)

    # 2. 谐波/打击乐分离(中值滤波)
    Hm = ndimage.median_filter(np.abs(Z), size=(1, 17))
    Pc = ndimage.median_filter(np.abs(Z), size=(17, 1))
    mask = Pc ** 2 / (Hm ** 2 + Pc ** 2 + 1e-9)
    P_perc = P * mask
    P_harm = P * (1.0 - mask)

    # 3. 高时间分辨率通量(hop=128)用于踩镲网格拟合
    f2, t2, Z2 = stft(x, 1024, 128)
    air_flux = spectral_flux_band(Z2, f2, 7000, 16000)
    fr2 = sr / 128
    idx, _ = signal.find_peaks(air_flux, height=3.0, prominence=3.0, distance=int(0.07 * fr2))
    t_air = t2[idx]

    # 拟合八分音符网格: 周期 + 相位
    score8, T8, phase8 = circular_grid_fit(t_air, np.ones_like(t_air), 0.2655, 0.2659, 0.000002)
    T = T8 * 2.0  # 四分音符单拍
    BPM = 60.0 / T
    # 八分网格相位 phase8 为偶数位, 奇数位(主拍)相位为 phase8 + T8
    beat0 = phase8 + T8
    bar_len = 4.0 * T
    bar0 = beat0 - T  # 第 1 小节起点, 位于音频起点之前 0.118s

    # 4. 逐拍表
    def section_of_bar(b):
        if b <= 5:
            return "前奏律动"
        if b <= 8:
            return "前奏抽高频与蓄力"
        if b <= 36:
            return "主律动A1"
        if b <= 44:
            return "间奏与第二次蓄力"
        if b <= 74:
            return "主律动A2"
        return "尾韵"

    def mmss(sec):
        if sec < 0:
            sec = 0.0
        m = int(sec // 60)
        s = sec - 60 * m
        return f"{m:02d}:{s:06.3f}"

    beats = []
    k = 0
    while True:
        bt = beat0 + k * T
        if bt > dur:
            break
        b = int(np.floor((bt - bar0) / bar_len)) + 1
        bib = int(k + 1) % 4 + 1
        beats.append({
            "beat_k": k,
            "bar": b,
            "beat_in_bar": bib,
            "time_s": round(bt, 4),
            "mmss": mmss(bt),
            "section": section_of_bar(b),
            "is_downbeat": bib == 1,
        })
        k += 1

    # 5. 鼓件事件检测(打击乐分量峰值 -> 吸附到十六分网格)
    sixteenth = T / 4.0
    perc_db = {
        "kick": db(band_sum(P_perc, f, 35, 120)),
        "clap": db(band_sum(P_perc, f, 1200, 5000)),
        "hat": db(band_sum(P_perc, f, 7000, 16000)),
        "body": db(band_sum(P_perc, f, 140, 350)),
    }
    thresholds = {"kick": (-24.0, 4.0, 0.12), "clap": (-27.0, 4.0, 0.12), "hat": (-42.0, 3.0, 0.05)}
    hit_rows = []

    def snap(bt):
        xb = (bt - bar0) / bar_len
        b = int(np.floor(xb))
        frac = (bt - bar0) - b * bar_len
        return b + 1, frac / sixteenth

    for inst, (thr, prom, dist) in thresholds.items():
        idx, props = signal.find_peaks(perc_db[inst], height=thr, prominence=prom, distance=int(dist * frame_rate))
        for j, i in enumerate(idx):
            b, pos = snap(t[i])
            if b < 1 or b > 76:
                continue
            hit_rows.append({
                "instrument": inst,
                "time_s": round(float(t[i]), 4),
                "bar": int(b),
                "pos16_exact": round(float(pos), 2),
                "pos16": int(round(pos)) % 16,
                "beat_float": round(float(pos / 4.0 + 1), 2),
                "strength_db": round(float(perc_db[inst][i]), 2),
                "prominence_db": round(float(props["prominences"][j]), 2),
                "section": section_of_bar(b),
            })

    hit_rows.sort(key=lambda r: (r["time_s"], r["instrument"]))
    # 标记填充小节: 拍手峰值 >= 8 的小节
    clap_per_bar = Counter(r["bar"] for r in hit_rows if r["instrument"] == "clap")
    fill_bars = sorted([b for b, c in clap_per_bar.items() if c >= 8 and b <= 74])
    for r in hit_rows:
        r["is_fill_bar"] = int(r["bar"] in fill_bars)

    # 6. 逐小节特征
    bands = {"low": (25, 150), "mid": (150, 600), "presence": (600, 2500), "high": (2500, 16000), "air": (7000, 16000)}
    E_full = {k: db(band_sum(P, f, *v)) for k, v in bands.items()}
    E_perc = {k: db(band_sum(P_perc, f, *v)) for k, v in bands.items()}
    rms_frame = db(P.sum(axis=0) / (N_FFT * N_FFT / 4.0))
    centroid = (f[:, None] * P).sum(axis=0) / (P.sum(axis=0) + 1e-9)
    bar_feats = []
    for b in range(1, 77):
        a = bar0 + (b - 1) * bar_len
        e = a + bar_len
        m = (t >= a) & (t < e)
        if m.sum() < 5:
            continue
        # 该小节内有效采样起点
        a_aud = max(a, 0.0)
        i0, i1 = int(a_aud * sr), min(int(min(e, dur) * sr), len(x))
        rms_time = float(np.sqrt(np.mean(x[i0:i1] ** 2))) if i1 > i0 else 0.0
        bar_feats.append({
            "bar": b,
            "start_s": round(a, 3),
            "end_s": round(min(e, dur), 3),
            "section": section_of_bar(b),
            "rms_db": round(float(db(np.array([rms_time ** 2 + 1e-12]))[0]), 2),
            "low_db": round(float(E_full["low"][m].mean()), 1),
            "mid_db": round(float(E_full["mid"][m].mean()), 1),
            "presence_db": round(float(E_full["presence"][m].mean()), 1),
            "high_db": round(float(E_full["high"][m].mean()), 1),
            "air_db": round(float(E_full["air"][m].mean()), 1),
            "centroid_hz": round(float(centroid[m].mean()), 0),
            "perc_kick_p95": round(float(np.percentile(perc_db["kick"][m], 95)), 1),
            "perc_clap_p95": round(float(np.percentile(perc_db["clap"][m], 95)), 1),
            "perc_hat_p95": round(float(np.percentile(perc_db["hat"][m], 95)), 1),
            "is_fill_bar": int(b in fill_bars),
        })

    # 7. 静音缺口精确定位
    env = np.sqrt(np.convolve(x ** 2, np.ones(128) / 128, mode="same"))
    gaps = []
    for a, b in [(16.4, 17.0), (93.0, 93.6), (159.5, dur)]:
        i0, i1 = int(a * sr), min(int(b * sr), len(x))
        idx = np.where(env[i0:i1] < 0.001)[0]
        if len(idx) == 0:
            continue
        # 取最长连续段
        runs = []
        start = prev = idx[0]
        for v in idx[1:]:
            if v == prev + 1:
                prev = v
            else:
                runs.append((start, prev))
                start = prev = v
        runs.append((start, prev))
        s, e = max(runs, key=lambda r: r[1] - r[0])
        if e - s > int(0.05 * sr):
            gaps.append({"start_s": round((i0 + s) / sr, 3), "end_s": round((i0 + e) / sr, 3), "duration_s": round((e - s) / sr, 3)})

    # 8. 分段
    def bar_t(b):
        return bar0 + (b - 1) * bar_len

    sections = [
        {"id": "A", "name": "前奏律动", "bar_start": 1, "bar_end": 5, "start_s": 0.0, "end_s": round(bar_t(6), 3), "desc": "铺底律动: 拨弦/合成器旋律起势, 反拍拍手在拍3, 踩镲八分铺底, 低音持续"},
        {"id": "B", "name": "前奏抽高频与蓄力", "bar_start": 6, "bar_end": 8, "start_s": round(bar_t(6), 3), "end_s": round(bar_t(9), 3), "desc": "踩镲与拍手抽离, 高频滤波收窄, 末段渐弱并在 16.626-16.867s 留出静音缺口, 为第一次进入蓄力"},
        {"id": "C", "name": "主律动A1", "bar_start": 9, "bar_end": 36, "start_s": round(bar_t(9), 3), "end_s": round(bar_t(37), 3), "desc": "全编制进入: 底鼓集中在小节前半, 拍3 拍手, 踩镲八分+十六分切分; 第16、30小节为滚奏填充"},
        {"id": "D", "name": "间奏与第二次蓄力", "bar_start": 37, "bar_end": 44, "start_s": round(bar_t(37), 3), "end_s": round(bar_t(45), 3), "desc": "编制变薄回到前奏色彩; 第42-44小节高频再次抽离, 93.172-93.417s 静音缺口后重落重拍"},
        {"id": "E", "name": "主律动A2", "bar_start": 45, "bar_end": 74, "start_s": round(bar_t(45), 3), "end_s": round(bar_t(75), 3), "desc": "主律动完整回归并加长: 前28小节复现 A1, 尾部追加2小节, 第52、66、74小节为滚奏填充"},
        {"id": "F", "name": "尾韵", "bar_start": 75, "bar_end": 76, "start_s": round(bar_t(75), 3), "end_s": round(dur, 3), "desc": "鼓组与高频退场, 尾音渐弱至静音"},
    ]
    key_points = [
        {"time_s": 0.0, "label": "音频起点(位于第1小节内约0.12s处)", "level": "起点"},
        {"time_s": round(beat0 + 0 * T, 3), "label": "第1个完整落点(第1小节第2拍)", "level": "拍点"},
        {"time_s": round(bar_t(6), 3), "label": "前奏抽高频起点(第6小节)", "level": "段落"},
        {"time_s": round(bar_t(9), 3), "label": "第一次重拍落点/Drop1(第9小节第1拍)", "level": "大卡点"},
        {"time_s": round(bar_t(16), 3), "label": "填充小节(第16小节, 滚奏推入第17小节)", "level": "填充"},
        {"time_s": round(bar_t(30), 3), "label": "填充小节(第30小节, 滚奏推入第31小节)", "level": "填充"},
        {"time_s": round(bar_t(37), 3), "label": "第一次抽鼓/间奏起点(第37小节)", "level": "段落"},
        {"time_s": round(bar_t(42), 3), "label": "间奏高频抽离起点(第42小节)", "level": "段落"},
        {"time_s": round(bar_t(45), 3), "label": "第二次重拍落点/Drop2(第45小节第1拍)", "level": "大卡点"},
        {"time_s": round(bar_t(52), 3), "label": "填充小节(第52小节, 滚奏推入第53小节)", "level": "填充"},
        {"time_s": round(bar_t(66), 3), "label": "填充小节(第66小节, 滚奏推入第67小节)", "level": "填充"},
        {"time_s": round(bar_t(74), 3), "label": "末次填充小节(第74小节, 滚奏推入第75小节)", "level": "填充"},
        {"time_s": round(bar_t(75), 3), "label": "尾韵起点(第75小节, 鼓组退场)", "level": "段落"},
        {"time_s": round(dur, 3), "label": "音频结束", "level": "终点"},
    ]
    segments = {
        "meta": {
            "file": MP3_LABEL,
            "duration_s": round(dur, 3),
            "bpm": round(BPM, 2),
            "beat_s": round(T, 5),
            "bar_s": round(bar_len, 5),
            "sixteenth_s": round(sixteenth, 5),
            "grid": {"beat0_s": round(beat0, 4), "bar1_start_s": round(bar0, 4), "note": "第1小节重拍位于音频起点前 0.118s, 音频从第1小节内切入"},
            "key_guess": "F大调 / d小调色彩",
            "fill_bars": fill_bars,
            "silence_gaps": gaps,
        },
        "sections": sections,
        "key_points": key_points,
    }

    # 9. 调性估计(平均色度与 Krumhansl 轮廓相关)
    pc_names = ["C", "C#", "D", "D#", "E", "F", "F#", "G", "G#", "A", "A#", "B"]
    m = (f >= 65) & (f <= 2000)
    midi = 69 + 12 * np.log2(f[m] / 440.0)
    pc = np.mod(np.round(midi).astype(int), 12)
    chroma = np.zeros((12, P_harm.shape[1]))
    for p in range(12):
        chroma[p] = P_harm[m][pc == p].sum(axis=0)
    avg = chroma.mean(axis=1)
    avg = avg / (avg.sum() + 1e-9)
    major = np.array([6.35, 2.23, 3.48, 2.33, 4.38, 4.09, 2.52, 5.19, 2.39, 3.66, 2.29, 2.88])
    minor = np.array([6.33, 2.68, 3.52, 5.38, 2.60, 3.53, 2.54, 4.75, 3.98, 2.69, 3.34, 3.17])
    km = {}
    for i in range(12):
        km["major_" + pc_names[i]] = float(np.corrcoef(np.roll(major, i), avg)[0, 1])
        km["minor_" + pc_names[i]] = float(np.corrcoef(np.roll(minor, i), avg)[0, 1])
    key_top = sorted(km.items(), key=lambda kv: -kv[1])[:3]

    # 10. 汇总
    def sec_rms(a, b):
        i0, i1 = int(max(a, 0) * sr), min(int(b * sr), len(x))
        return round(float(20 * np.log10(np.sqrt(np.mean(x[i0:i1] ** 2)) + 1e-9)), 2)

    for s in sections:
        s["rms_db"] = sec_rms(s["start_s"], s["end_s"])

    pos_tally = {}
    for arm in ["kick", "clap", "hat"]:
        pos_tally[arm] = {}
        for sec_name, (a, b) in {"主律动A1": (9, 36), "主律动A2": (45, 74)}.items():
            c = Counter(r["pos16"] for r in hit_rows if r["instrument"] == arm and a <= r["bar"] <= b and r["bar"] not in fill_bars)
            pos_tally[arm][sec_name] = {str(i): c.get(i, 0) for i in range(16)}

    loud = measure_loudness(MP3)
    if loud is not None:
        loudness = dict(loud)
        loudness["note"] = "由 ffmpeg ebur128=peak=true 实测"
    else:
        loudness = {"integrated_lufs": None, "lra_lu": None, "true_peak_dbfs": None,
                    "note": "未测量: ffmpeg 不可用或 ebur128 输出解析失败, 不得填写死的响度值"}

    summary = {
        "file": {"path": MP3_LABEL, "duration_s": round(dur, 3), "sample_rate": sr, "channels": "stereo", "bitrate_kbps": 128},
        "tempo": {"bpm": round(BPM, 2), "beat_s": round(T, 5), "bar_s": round(bar_len, 5), "sixteenth_s": round(sixteenth, 5), "grid_confidence": round(float(score8), 3), "beat_count": len(beats), "bar_count": 76},
        "loudness": loudness,
        "key": {"top": key_top, "chroma_mean": {pc_names[i]: round(float(avg[i]), 3) for i in range(12)}},
        "sections": sections,
        "fill_bars": fill_bars,
        "silence_gaps": gaps,
        "hit_counts": {arm: int(sum(1 for r in hit_rows if r["instrument"] == arm)) for arm in ["kick", "clap", "hat"]},
        "pos16_tally": pos_tally,
        "fill_roll_positions": {str(b): sorted(set(r["pos16"] for r in hit_rows if r["bar"] == b and r["instrument"] == "clap")) for b in fill_bars},
        "bar_duration_check": {"first_beat_s": round(beat0, 4), "bar1_start_s": round(bar0, 4), "bar9_start_s": round(bar_t(9), 4), "bar37_start_s": round(bar_t(37), 4), "bar45_start_s": round(bar_t(45), 4), "bar75_start_s": round(bar_t(75), 4)},
    }

    # 11. 写文件
    import csv

    with open(os.path.join(OUT, "beats.csv"), "w", newline="", encoding="utf-8") as fp:
        wr = csv.DictWriter(fp, fieldnames=list(beats[0].keys()), lineterminator="\n")
        wr.writeheader()
        wr.writerows(beats)
    with open(os.path.join(OUT, "drum_hits.csv"), "w", newline="", encoding="utf-8") as fp:
        wr = csv.DictWriter(fp, fieldnames=list(hit_rows[0].keys()), lineterminator="\n")
        wr.writeheader()
        wr.writerows(hit_rows)
    with open(os.path.join(OUT, "bar_features.csv"), "w", newline="", encoding="utf-8") as fp:
        wr = csv.DictWriter(fp, fieldnames=list(bar_feats[0].keys()), lineterminator="\n")
        wr.writeheader()
        wr.writerows(bar_feats)
    with open(os.path.join(OUT, "segments.json"), "w", encoding="utf-8", newline="\n") as fp:
        json.dump(segments, fp, ensure_ascii=False, indent=2)
        fp.write("\n")
    with open(os.path.join(OUT, "summary.json"), "w", encoding="utf-8", newline="\n") as fp:
        json.dump(summary, fp, ensure_ascii=False, indent=2)
        fp.write("\n")

    # 12. 图表
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    from matplotlib.ticker import FuncFormatter

    matplotlib.rcParams["font.sans-serif"] = ["Microsoft YaHei", "SimHei", "Noto Sans CJK SC", "DejaVu Sans"]
    matplotlib.rcParams["axes.unicode_minus"] = False

    def mmss_fmt(v, _):
        m = int(v // 60)
        s = v - 60 * m
        return f"{m}:{s:04.1f}"

    sec_colors = {"A": "#f4d35e", "B": "#ee964b", "C": "#4caf7a", "D": "#9b7ede", "E": "#3d8bd9", "F": "#9aa0a6"}
    sec_list = [(s["start_s"], s["end_s"], s["name"], sec_colors[s["id"]]) for s in sections]

    def shade(ax, alpha=0.10):
        for a, b, name, c in sec_list:
            ax.axvspan(a, b, color=c, alpha=alpha, lw=0)

    # 图1 全曲总览: 分频段能量 + 小节 RMS + 结构色带
    fig, axs = plt.subplots(4, 1, figsize=(20, 12), sharex=True, gridspec_kw={"height_ratios": [1.6, 1.4, 1.4, 0.8]})
    ax = axs[0]
    # 对能量曲线做 0.1s 平滑
    def smooth(v, wlen=int(0.08 * frame_rate)):
        return np.convolve(v, np.ones(wlen) / wlen, mode="same")

    shade(ax)
    ax.plot(t, smooth(E_full["low"]) - 6, lw=1.0, color="#222222", label="低频 25-150Hz (下移6dB显示)")
    ax.plot(t, smooth(E_full["mid"]) , lw=1.0, color="#e07a2f", label="中频 150-600Hz")
    ax.plot(t, smooth(E_full["presence"]), lw=1.0, color="#2e8b57", label="中高频 0.6-2.5kHz")
    ax.plot(t, smooth(E_full["air"]), lw=1.0, color="#6a4cd9", label="空气感 7-16kHz")
    ax.set_ylim(-72, -8)
    ax.set_ylabel("分频段能量 (dB)")
    ax.legend(loc="lower right", ncol=4, fontsize=8, framealpha=0.9)
    ax.set_title("we-never.mp3 全曲结构总览 (112.91 BPM, 4/4, 76 小节)")
    for a, b, name, c in sec_list:
        ax.text((a + b) / 2, -11, name, ha="center", va="top", fontsize=8, color="#333333")

    ax = axs[1]
    bars_t = [(bf["start_s"] + bf["end_s"]) / 2 for bf in bar_feats]
    shade(ax)
    ax.plot(bars_t, [bf["rms_db"] for bf in bar_feats], "-o", ms=3, lw=1.2, color="#1d3557", label="小节 RMS (dBFS)")
    ax.set_ylabel("小节 RMS (dBFS)")
    ax.set_ylim(-46, -8)
    ax.set_xlim(0, dur)
    ax.grid(alpha=0.3)
    ax.legend(loc="lower left", fontsize=8)

    ax = axs[2]
    shade(ax)
    ax.plot(bars_t, [bf["centroid_hz"] for bf in bar_feats], "-o", ms=3, lw=1.2, color="#8e44ad", label="频谱重心 (Hz)")
    ax.set_ylabel("频谱重心 (Hz)")
    ax.set_xlim(0, dur)
    ax.grid(alpha=0.3)
    ax.legend(loc="upper right", fontsize=8)
    ax.xaxis.set_major_formatter(FuncFormatter(mmss_fmt))

    ax = axs[3]
    bars = [bf["bar"] for bf in bar_feats]
    for r in hit_rows:
        y = {"kick": 0, "clap": 1, "hat": 2}[r["instrument"]]
        ax.vlines(r["time_s"], y - 0.35, y + 0.35, lw=0.5, color={"kick": "#1d3557", "clap": "#e63946", "hat": "#999999"}[r["instrument"]])
    ax.set_yticks([0, 1, 2])
    ax.set_yticklabels(["底鼓", "拍手/军鼓", "踩镲"])
    ax.set_ylim(-0.6, 2.6)
    ax.set_xlabel("时间 (分:秒)")
    ax.xaxis.set_major_formatter(FuncFormatter(mmss_fmt))
    ax.set_xticks(np.arange(0, dur + 1, 10))
    for a, b, name, c in sec_list:
        ax.axvspan(a, b, color=c, alpha=0.08, lw=0)
    fig.tight_layout()
    fig.savefig(os.path.join(FIG, "overview.png"), dpi=130)
    plt.close(fig)

    # 图2 逐小节能量柱与结构
    fig, ax = plt.subplots(figsize=(20, 6))
    shade(ax, 0.18)
    colors = [sec_colors[s["id"]] for s in sections]
    bar_colors = []
    for bf in bar_feats:
        sid = [s["id"] for s in sections if s["name"] == bf["section"]][0]
        bar_colors.append(sec_colors[sid])
    ax.bar(bars, [bf["rms_db"] for bf in bar_feats], color=bar_colors, edgecolor="#333333", lw=0.4)
    for b in fill_bars:
        bi = bars.index(b)
        ax.text(b, bar_feats[bi]["rms_db"] + 0.8, "填充", ha="center", fontsize=7, rotation=90, color="#b00020")
    for s in sections:
        ax.text((s["bar_start"] + s["bar_end"]) / 2, -32, s["name"], ha="center", fontsize=9, color="#222222", weight="bold")
    ax.set_xticks(np.arange(0, 77, 2))
    ax.set_xlim(0.2, 76.8)
    ax.set_ylim(-34, -8)
    ax.set_xlabel("小节编号 (4/4, 每小节 2.1256 秒)")
    ax.set_ylabel("小节 RMS (dBFS)")
    ax.set_title("逐小节响度与结构分段")
    ax.grid(axis="y", alpha=0.3)
    fig.tight_layout()
    fig.savefig(os.path.join(FIG, "bar-structure.png"), dpi=130)
    plt.close(fig)

    # 图3 鼓型热力图: 主律动A1/A2 非填充小节 16 分位置命中次数
    fig, axs = plt.subplots(1, 3, figsize=(18, 4.2), sharey=True)
    for ax, arm in zip(axs, ["kick", "clap", "hat"]):
        mat = np.array([[pos_tally[arm]["主律动A1"].get(str(i), 0), pos_tally[arm]["主律动A2"].get(str(i), 0)] for i in range(16)], dtype=float)
        im = ax.imshow(mat, cmap="YlOrRd", aspect="auto", origin="lower")
        ax.set_xticks([0, 1])
        ax.set_xticklabels(["主律动A1\n(小节9-36)", "主律动A2\n(小节45-74)"])
        ax.set_yticks(range(16))
        ax.set_yticklabels([f"{i}" + (" ★" if i in (0, 4, 8, 12) else "") for i in range(16)], fontsize=8)
        ax.set_ylabel("十六分位置 (0=拍1, 4=拍2, 8=拍3, 12=拍4)")
        title = {"kick": "底鼓 Kick", "clap": "拍手/军鼓 Clap", "hat": "踩镲 Hi-hat"}[arm]
        ax.set_title(title)
        for i in range(16):
            for j in range(2):
                v = int(mat[i, j])
                if v:
                    ax.text(j, i, str(v), ha="center", va="center", fontsize=8, color="black" if v < mat.max() * 0.7 else "white")
        fig.colorbar(im, ax=ax, fraction=0.046, pad=0.04)
    fig.suptitle("主律动鼓型在十六分网格上的落点统计 (不含填充小节)", fontsize=12)
    fig.tight_layout()
    fig.savefig(os.path.join(FIG, "drum-pattern.png"), dpi=130)
    plt.close(fig)

    # 图4 四小节放大节拍图 (小节9-12, 16.9-25.4s)
    a, b = bar_t(9), bar_t(13)
    m = (t >= a) & (t <= b)
    fig, axs = plt.subplots(2, 1, figsize=(20, 9), sharex=True, gridspec_kw={"height_ratios": [2.2, 1]})
    fm = f <= 12000
    axs[0].pcolormesh(t[m], f[fm], 20 * np.log10(np.abs(Z[fm][:, m]) + 1e-5), cmap="magma", vmin=-80, vmax=-12, shading="auto")
    axs[0].set_yscale("symlog", linthresh=200)
    axs[0].set_ylim(25, 14000)
    axs[0].set_ylabel("频率 (Hz, 对数刻度)")
    for bb in range(8, 13):
        for j in range(1, 5):
            tt_ = bar_t(bb) + (j - 1) * T
            if tt_ < a or tt_ > b:
                continue
            axs[0].axvline(tt_, color="cyan" if j == 1 else "white", lw=1.4 if j == 1 else 0.6, alpha=0.9 if j == 1 else 0.5)
            axs[0].text(tt_, 9000, f"小节{bb}-拍{j}", color="cyan" if j == 1 else "white", fontsize=8, rotation=90, va="top", ha="right")
        for p in range(16):
            tt_ = bar_t(bb) + p * sixteenth
            if a <= tt_ <= b and p % 4 != 0:
                axs[0].axvline(tt_, color="white", lw=0.3, alpha=0.25)
    axs[1].plot(t[m], smooth(onset)[m], lw=0.8, color="#111111", label="Mel 谱通量起音包络")
    for bb in range(9, 13):
        for j in range(1, 5):
            tt_ = bar_t(bb) + (j - 1) * T
            if a <= tt_ <= b:
                axs[1].axvline(tt_, color="tab:red" if j == 1 else "gray", lw=1.0 if j == 1 else 0.5, alpha=0.8 if j == 1 else 0.4)
    axs[1].set_ylabel("起音强度 (归一化)")
    axs[1].set_xlabel("时间 (秒)")
    axs[1].legend(loc="upper right", fontsize=8)
    axs[1].set_xlim(a, b)
    axs[1].set_xticks(np.arange(a, b + 0.01, T))
    axs[1].xaxis.set_major_formatter(FuncFormatter(mmss_fmt))
    axs[0].set_title("小节9-12 (16.887-25.389s) 时频图与逐拍网格: 青色=小节重拍, 白线=四分拍, 细线=十六分")
    fig.tight_layout()
    fig.savefig(os.path.join(FIG, "zoom-bars-9-12.png"), dpi=130)
    plt.close(fig)

    # 图5 间奏放大 (小节40-45, 约 82.8-95.5s)
    a, b = bar_t(40), bar_t(46)
    m = (t >= a) & (t <= b)
    fig, axs = plt.subplots(2, 1, figsize=(20, 9), sharex=True, gridspec_kw={"height_ratios": [2, 1]})
    axs[0].plot(t[m], smooth(E_full["air"])[m], lw=1.2, color="#6a4cd9", label="空气感 7-16kHz")
    axs[0].plot(t[m], smooth(E_full["presence"])[m], lw=1.2, color="#2e8b57", label="中高频 0.6-2.5kHz")
    axs[0].plot(t[m], smooth(E_full["low"])[m] - 6, lw=1.2, color="#222222", label="低频 25-150Hz (下移6dB)")
    axs[0].set_ylabel("分频段能量 (dB)")
    axs[0].legend(loc="lower right", fontsize=8)
    axs[0].grid(alpha=0.3)
    for bb in range(40, 46):
        for j in range(1, 5):
            tt_ = bar_t(bb) + (j - 1) * T
            if a <= tt_ <= b:
                axs[0].axvline(tt_, color="red" if j == 1 else "gray", lw=1.2 if j == 1 else 0.5, alpha=0.8 if j == 1 else 0.4)
                if j == 1:
                    axs[0].text(tt_, -47, f"小节{bb}", color="red", fontsize=8, ha="left")
    axs[1].plot(t[m], x[int(a * sr):int(b * sr)][:int(m.sum() * HOP - (N_FFT - HOP))] if False else np.interp(t[m], np.arange(len(x)) / sr, np.sqrt(np.convolve(x ** 2, np.ones(512) / 512, mode="same"))), lw=0.8, color="#111111")
    axs[1].set_ylabel("RMS 包络")
    axs[1].set_xlabel("时间 (分:秒)")
    axs[1].set_xlim(a, b)
    axs[1].grid(alpha=0.3)
    axs[0].set_title("间奏与回归 (小节40-45): 高频抽离, 静音缺口 93.172-93.417s, 小节45 重拍回归")
    fig.tight_layout()
    fig.savefig(os.path.join(FIG, "breakdown.png"), dpi=130)
    plt.close(fig)

    print("BPM %.3f beat %.5f bar %.5f" % (BPM, T, bar_len))
    print("grid: beat0 %.4f bar0 %.4f" % (beat0, bar0))
    print("bars: 6 %.3f 9 %.3f 16 %.3f 30 %.3f 37 %.3f 42 %.3f 45 %.3f 52 %.3f 66 %.3f 74 %.3f 75 %.3f 76 %.3f" % tuple(bar_t(v) for v in [6, 9, 16, 30, 37, 42, 45, 52, 66, 74, 75, 76]))
    print("fill bars:", fill_bars)
    print("gaps:", gaps)
    print("key top:", key_top)
    print("hit counts:", summary["hit_counts"])
    print("beats:", len(beats))


if __name__ == "__main__":
    main()