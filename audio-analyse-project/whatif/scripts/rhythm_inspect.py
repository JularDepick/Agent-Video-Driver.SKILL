"""Band-wise onset peak detection for kick, snare/clap and hi-hat transients."""
import sys
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parent.parent
HERE = Path(__file__).resolve().parent
for shared in (HERE.parents[1] / "scripts", HERE / "shared"):
    if (shared / "beat_grid.py").is_file():
        sys.path.insert(0, str(shared))
        break

from audio_features import band_onset_envelope, stft_magnitude  # noqa: E402
from audio_io import read_f32  # noqa: E402
from beat_grid import peak_times, phase_histogram  # noqa: E402

SR = 44100
HOP = 128
NFFT = 2048
x = read_f32(ROOT / "temp" / "stereo44k.f32", channels=2).mean(axis=1)
fps = SR / HOP
f, t, S = stft_magnitude(x, SR, n_fft=NFFT, hop=HOP)
print("frames", S.shape, "fps", fps)

kick, kick_e = band_onset_envelope(S, f, 35, 120)
snare, snare_e = band_onset_envelope(S, f, 1200, 4500)
hat, hat_e = band_onset_envelope(S, f, 6000, 11000)

for name, env in [("kick", kick), ("snare", snare), ("hat", hat)]:
    tt, hh = peak_times(env, fps)
    iv = np.diff(tt)
    hist, edges = np.histogram(iv, bins=np.arange(0.05, 1.2, 0.02))
    top = np.argsort(hist)[::-1][:6]
    print(
        "\n[%s] peaks %d, 主要间隔(s):" % (name, len(tt)),
        ", ".join("%.2f-%0.2f:%d" % (edges[i], edges[i + 1], hist[i]) for i in top),
    )
    for a, b in [(46, 54), (100, 108), (130, 138), (184, 190)]:
        m = (tt >= a) & (tt < b)
        print("  %d-%ds: " % (a, b) + " ".join("%.2f" % v for v in tt[m][:40]))

# 四分音符周期实际读取 analysis/grid.npz 键 T8 的 2 倍; 不在此写死网格值.
# grid.npz 由 grid_fit.py 生成, 首次跑本脚本前若缺失, 给出告警并以已知 T8 回退, 不冒充取自网格.
try:
    _grid = np.load(ROOT / "analysis" / "grid.npz")
    period = 2 * float(_grid["T8"])
except (FileNotFoundError, KeyError, OSError):
    print("[警告] 未读到 analysis/grid.npz, 周期按已知 T8=0.276955 回退; 重跑 grid_fit.py 后再核对")
    period = 2 * 0.276955
for name, env in [("kick", kick), ("snare", snare), ("hat", hat)]:
    tt, hh = peak_times(env, fps)
    tt2 = tt[(tt > 45) & (tt < 230)]
    h = phase_histogram(tt2, period)
    print("\n[%s] 相位直方图(相对 0.55391s 周期, 24 格, 峰值格 %d/24):" % (name, int(np.argmax(h))))
    print("  " + " ".join(str(v) for v in h))
    h2 = phase_histogram(tt2, period / 2)
    print("  半周期(8分音符)直方图 峰值 %d/24: " % int(np.argmax(h2)) + " ".join(str(v) for v in h2))

np.savez(ROOT / "analysis" / "onsets_hi.npz", kick=kick, snare=snare, hat=hat, fps=fps)