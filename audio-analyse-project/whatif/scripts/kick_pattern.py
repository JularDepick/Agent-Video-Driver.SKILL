"""Low-frequency kick envelope phase statistics and gated-section event details."""
import sys
from pathlib import Path

import numpy as np
from scipy import signal

ROOT = Path(__file__).resolve().parent.parent
HERE = Path(__file__).resolve().parent
for shared in (HERE.parents[1] / "scripts", HERE / "shared"):
    if (shared / "audio_features.py").is_file():
        sys.path.insert(0, str(shared))
        break

from audio_features import frame_rms_envelope, moving_average, window_peak  # noqa: E402
from audio_io import read_f32  # noqa: E402

SR = 44100
x = read_f32(ROOT / "temp" / "stereo44k.f32", channels=2).mean(axis=1).astype(np.float64)
sos = signal.butter(4, [35, 110], btype="band", fs=SR, output="sos")
y = signal.sosfiltfilt(sos, x)
te, env = frame_rms_envelope(y, SR, hop_s=441 / SR)
env = moving_average(env, 2)
envn = env / (np.percentile(env, 99.5) + 1e-12)
fps_env = 1.0 / (441 / SR)
G = np.load(ROOT / "analysis" / "grid.npz")
ks, ts = G["ks"], G["ts"]
kv = np.array([window_peak(envn, fps_env, t, pre_s=0.02, post_s=0.09) for t in ts])
np.save(ROOT / "analysis" / "subkick.npy", kv)

secs = [("S0 前奏", 0, 8.86), ("S1 引子", 8.86, 35.45), ("S2 预副", 35.45, 44.31), ("S3 过门", 44.31, 46.53),
        ("S4 主段B1", 46.53, 79.76), ("S5 门控间奏", 79.76, 99.70), ("S6 主段B2", 99.70, 115.21),
        ("S7 抽离C1", 115.21, 128.51), ("S8 回升D0", 128.51, 130.72), ("S9 主段D1", 130.72, 146.23),
        ("S10 主段D2", 146.23, 179.47), ("S11 回升E1", 179.47, 188.33), ("S12 门控E2", 188.33, 199.41),
        ("S13 抽离F1", 199.41, 217.13), ("S14 回归F2", 217.13, 221.56), ("S15 抽离F3", 221.56, 230.43),
        ("S16 静默", 230.43, 232.64), ("S17 尾段", 232.64, 240.0)]
print("段落 | 8分相位底鼓强度 (每格 - 最大值归一, 0-9) | 强拍占比")
for name, a, b in secs:
    m = (ts >= a) & (ts < b)
    vals = [kv[m][(ks[m] % 8) == p].mean() if ((ks[m] % 8) == p).any() else 0.0 for p in range(8)]
    s = " ".join("%d" % min(9, int(v * 9)) for v in vals)
    print("%-12s %6.2f-%6.2f | %s | %.2f" % (name, a, b, s, float(np.mean(kv[m] > 0.5))))

d = np.load(ROOT / "analysis" / "rms10ms.npz")
t = d["t"]
db = np.convolve(d["db"], np.ones(3) / 3, mode="same")
print("\n门控/停顿窗口内 LOUD(> -21) 突发段:")
wins = [(81.0, 91.2), (116.0, 131.0), (136.8, 140.0), (144.6, 146.6), (154.5, 173.2), (179.3, 184.2), (189.6, 200.0), (222.0, 235.0)]
for a, b in wins:
    m = (t >= a) & (t < b)
    tt = t[m]
    dd = db[m]
    loud = dd > -21
    segs = []
    i = 0
    while i < len(loud):
        if loud[i]:
            j = i
            while j < len(loud) and loud[j]:
                j += 1
            if (j - i) * 0.01 >= 0.08:
                segs.append((tt[i], tt[j - 1] + 0.01))
            i = j
        else:
            i += 1
    print("窗口 %.1f-%.1f: %d 个突发 -> " % (a, b, len(segs)) + " ".join("%.2f-%.2f(%.2fs)" % (s, e, e - s) for s, e in segs))