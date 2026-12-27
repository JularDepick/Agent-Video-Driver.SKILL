"""Sample drum onset strength at eighth-note grid points and summarize patterns."""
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

from audio_features import window_peak  # noqa: E402

o = np.load(ROOT / "analysis" / "onsets_hi.npz")
fps = float(o["fps"])


def nrm(x):
    return x / (np.percentile(x, 99.5) + 1e-12)


K, S, H = nrm(o["kick"]), nrm(o["snare"]), nrm(o["hat"])
G = np.load(ROOT / "analysis" / "grid.npz")
ks, ts, T8 = G["ks"], G["ts"], float(G["T8"])

kick_v = np.array([window_peak(K, fps, t, pre_s=0.02, post_s=0.05) for t in ts])
snare_v = np.array([window_peak(S, fps, t, pre_s=0.02, post_s=0.05) for t in ts])
hat_v = np.array([window_peak(H, fps, t, pre_s=0.02, post_s=0.05) for t in ts])
np.savez(ROOT / "analysis" / "eighth_drums.npz", k=ks, t=ts, kick=kick_v, snare=snare_v, hat=hat_v)
print("整体: kick/snare/hat 按 8 分格点相位 (k mod 8) 均值:")
for mod in range(8):
    m = (ks % 8) == mod
    print("  相位 %d: kick %.3f  snare %.3f  hat %.3f" % (mod, kick_v[m].mean(), snare_v[m].mean(), hat_v[m].mean()))
print("按 16 相位:")
for mod in range(16):
    m = (ks % 16) == mod
    print("  相位 %2d: kick %.3f  snare %.3f  hat %.3f" % (mod, kick_v[m].mean(), snare_v[m].mean(), hat_v[m].mean()))

secs = [(0, 9), (9, 28), (28, 46.5), (46.5, 83.6), (83.6, 100.5), (100.5, 127.5), (127.5, 146.5), (146.5, 163.8), (163.8, 181.0), (181.0, 200.3), (200.3, 230.4), (230.4, 240)]
for a, b in secs:
    m = (ts >= a) & (ts < b)
    if m.sum() == 0:
        continue
    line_k = " ".join("%d" % (0 if kick_v[m][(ks[m] % 8) == p].mean() < 0.25 else (1 if kick_v[m][(ks[m] % 8) == p].mean() < 0.6 else 2)) for p in range(8))
    line_s = " ".join("%d" % (0 if snare_v[m][(ks[m] % 8) == p].mean() < 0.25 else (1 if snare_v[m][(ks[m] % 8) == p].mean() < 0.6 else 2)) for p in range(8))
    print("段 %5.1f-%5.1f s (格 %d-%d): kick[%s]  snare[%s]" % (a, b, ks[m][0], ks[m][-1], line_k, line_s))