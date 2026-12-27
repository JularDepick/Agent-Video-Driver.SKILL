"""Fit the eighth-note grid from high-frequency transients and save analysis/grid.npz."""
import sys
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parent.parent
HERE = Path(__file__).resolve().parent
for shared in (HERE.parents[1] / "scripts", HERE / "shared"):
    if (shared / "beat_grid.py").is_file():
        sys.path.insert(0, str(shared))
        break

from beat_grid import fit_eighth_grid  # noqa: E402

o = np.load(ROOT / "analysis" / "onsets_hi.npz")
fps = float(o["fps"])
res = fit_eighth_grid(o["hat"], o["snare"], fps, duration=240.0)
t0 = res["t0"]
T8 = res["period"]
print("用于配准的高频峰数:", res["kept_peaks"])
print("8分音符周期 T8=%.6f s  R=%.4f  相位=%.4f s" % (T8, res["score"], res["t0"]))
Tq = 2 * T8
print("四分音符 %.3f BPM, 四分周期 %.6f s, 小节(4/4) %.6f s" % (60 / Tq, Tq, 4 * Tq))
print("精修: t0=%.5f s  T8=%.6f s  -> %.4f BPM(四分), 残差中位 %.1f ms, 峰数 %d" % (t0, T8, 60 / (2 * T8), res["median_residual_ms"], res["kept_peaks"]))
print("8分格数量:", len(res["ts"]), "首:", (int(res["ks"][0]), float(res["ts"][0])), "末:", (int(res["ks"][-1]), float(res["ts"][-1])))
np.savez(ROOT / "analysis" / "grid.npz", t0=t0, T8=T8, k0=res["k0"], ks=res["ks"], ts=res["ts"],
         score=res["score"], median_residual_ms=res["median_residual_ms"], kept_peaks=res["kept_peaks"])