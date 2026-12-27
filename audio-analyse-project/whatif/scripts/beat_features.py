"""Per-eighth-note feature table and boundary detection. Writes analysis/beat_eighths.csv and analysis/rms10ms.npz."""
import csv
import os
import sys
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parent.parent
HERE = Path(__file__).resolve().parent
for shared in (HERE.parents[1] / "scripts", HERE / "shared"):
    if (shared / "audio_features.py").is_file():
        sys.path.insert(0, str(shared))
        break

from audio_features import frame_rms_envelope, stft_magnitude  # noqa: E402
from audio_io import read_f32  # noqa: E402

SR = 44100
HOP = 256
NFFT = 2048
x = read_f32(ROOT / "temp" / "stereo44k.f32", channels=2)
mono = x.mean(axis=1)
side = (x[:, 0] - x[:, 1]) / 2.0
f, t, S = stft_magnitude(mono, SR, n_fft=NFFT, hop=HOP)
_, _, Ss = stft_magnitude(side, SR, n_fft=NFFT, hop=HOP)
fps = SR / HOP
G = np.load(ROOT / "analysis" / "grid.npz")
ks, ts, T8 = G["ks"], G["ts"], float(G["T8"])

bands = {"sub": (20, 80), "bass": (80, 200), "lowmid": (200, 600), "mid": (600, 2500), "highmid": (2500, 6000), "high": (6000, 11000)}
env_t, env_rms = frame_rms_envelope(mono, SR, hop_s=0.01)
_, env_side = frame_rms_envelope(side, SR, hop_s=0.01)

rows = []
for k, tc in zip(ks, ts):
    tc = float(tc)
    a = max(0, int((tc - 0.025) * fps))
    b = min(S.shape[1], int((tc + 0.045) * fps))
    if b <= a:
        b = a + 1
    seg = S[:, a:b]
    rms_db = float(20 * np.log10(np.sqrt(np.mean(seg ** 2)) + 1e-9))
    rec = {"k": int(k), "t": round(tc, 4), "rms_db": round(rms_db, 2)}
    for name, (lo, hi) in bands.items():
        m = (f >= lo) & (f < hi)
        e = float(np.sum(seg[m] ** 2))
        rec["e_" + name] = round(10 * np.log10(e + 1e-12), 2)
    a2 = max(0, int((tc - 0.025) * fps))
    b2 = min(S.shape[1], int((tc + 0.045) * fps))
    tot_seg = np.sum(seg ** 2) + 1e-12
    rec["low_frac"] = round(float(np.sum(seg[(f < 200)] ** 2) / tot_seg), 3)
    rec["high_frac"] = round(float(np.sum(seg[(f >= 2500)] ** 2) / tot_seg), 3)
    rec["side_ratio"] = round(float(np.mean(Ss[:, a2:b2]) / (np.mean(seg) + 1e-9)), 3)
    rows.append(rec)

with open(ROOT / "analysis" / "beat_eighths.csv", "w", newline="", encoding="utf-8") as fp:
    wr = csv.DictWriter(fp, fieldnames=list(rows[0].keys()), lineterminator="\n")
    wr.writeheader()
    wr.writerows(rows)
print("写入 analysis/beat_eighths.csv, 行数", len(rows))

db10 = 20 * np.log10(env_rms + 1e-9)
quiet = db10 < -62
spans = []
i = 0
while i < len(quiet):
    if quiet[i]:
        j = i
        while j < len(quiet) and quiet[j]:
            j += 1
        if (j - i) * 0.01 >= 0.05:
            spans.append((round(i * 0.01, 2), round(j * 0.01, 2), round(float(db10[i:j].min()), 1)))
        i = j
    else:
        i += 1
print("低于 -62 dB 的停顿区间 (起, 止, 最低dB):")
for s in spans:
    print("  ", s)

step = 15
w = 15
db_win = np.array([np.mean(db10[i:i + w]) for i in range(0, len(db10) - w, step)])
tt_win = np.arange(len(db_win)) * step * 0.01
d = np.abs(np.diff(db_win))
cand = np.where(d > 6)[0]
print("能量跳变(|dB 差|>6):")
for c in cand:
    print("  t=%.2f  %.1f -> %.1f dB (跳变 %.1f)" % (tt_win[c + 1], db_win[c], db_win[c + 1], d[c]))
np.savez(ROOT / "analysis" / "rms10ms.npz", t=env_t, db=db10, side=env_side)