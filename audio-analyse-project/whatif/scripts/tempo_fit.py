"""Precise BPM and beat phase fitting from precomputed flux features."""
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

from audio_features import fft_tempo_peak, grid_score, normalize_flux  # noqa: E402

d = np.load(ROOT / "analysis" / "features.npz")
fps = float(d["fps"])
t = d["t"]
duration = float(t[-1]) if len(t) else 240.0
flux = d["flux_all"].copy()
bass = (d["flux_sub"] + d["flux_bass"]).copy()
high = (d["flux_high"] + d["flux_highmid"]).copy()

env_all = normalize_flux(flux, fps)
env_bass = normalize_flux(bass, fps)
env_high = normalize_flux(high, fps)
env = 0.5 * env_bass + 0.5 * env_high

for name, e in [("all", env_all), ("bass", env_bass), ("high", env_high), ("mix", env)]:
    print("FFT %s: %.3f BPM" % (name, fft_tempo_peak(e, fps)))

bpm0 = fft_tempo_peak(env, fps)
start = 20.0
best = (0, bpm0, 0)
for bpm in np.arange(bpm0 - 0.04, bpm0 + 0.04, 0.002):
    period = 60.0 / bpm
    for ph in np.arange(0, period, 0.004):
        sc = grid_score(env, fps, bpm, start + ph, duration)
        if sc > best[0]:
            best = (sc, bpm, ph)
print("精搜 best: score %.4f bpm %.3f phase_rel20 %.4f" % best)
bpm = best[1]
period = 60.0 / bpm
ph_abs = (start + best[2]) % period
print("BPM=%.3f period=%.5f s 拍点 t_k = %.4f + k*%.5f" % (bpm, period, ph_abs, period))

print("每 20s 窗口独立最优相位与全局网格的偏差(ms), 以及该窗口网格得分:")
for a in range(0, int(np.floor(duration)), 20):
    b = min(duration, a + 20)
    bb = (0, 0)
    for ph in np.arange(0, period, 0.002):
        sc = grid_score(env, fps, bpm, a + ph, b)
        if sc > bb[0]:
            bb = (sc, ph)
    indep_abs = (a + bb[1]) % period
    diff = (indep_abs - ph_abs) % period
    if diff > period / 2:
        diff -= period
    gsc = grid_score(env, fps, bpm, a + ((ph_abs - a) % period), b)
    print("  %3d-%3ds  独立相位偏移 %+6.1f ms  全局网格得分 %.3f" % (a, b, diff * 1000, gsc))

for name, e in [("bass", env_bass), ("high", env_high), ("all", env_all)]:
    bb = (0, 0)
    for ph in np.arange(0, period, 0.002):
        sc = grid_score(e, fps, bpm, start + ph, duration)
        if sc > bb[0]:
            bb = (sc, ph)
    ab = (start + bb[1]) % period
    dd = (ab - ph_abs) % period
    if dd > period / 2:
        dd -= period
    print("%s: 相对主网格相位差 %+.1f ms, 得分 %.3f" % (name, dd * 1000, bb[0]))

np.savez(
    ROOT / "analysis" / "env.npz",
    env=env,
    env_bass=env_bass,
    env_high=env_high,
    env_all=env_all,
    bpm=bpm,
    period=period,
    ph_abs=ph_abs,
)