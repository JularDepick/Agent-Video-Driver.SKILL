"""Audio feature and tempo analysis. Writes analysis/features.npz and prints tempo candidates."""
import json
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

from audio_features import (  # noqa: E402
    DEFAULT_BANDS,
    band_energy,
    energy_and_centroid,
    log_flux_bands,
    smooth,
    stft_magnitude,
    tempo_candidates_acf,
)
from audio_io import read_f32  # noqa: E402

SR = 22050
HOP = 256
NFFT = 2048
mono = read_f32(ROOT / "temp" / "mono22k.f32")
N = len(mono)
dur = N / SR
print("samples", N, "duration", round(dur, 3))

f, t, S = stft_magnitude(mono, SR, n_fft=NFFT, hop=HOP)
fps = SR / HOP
print("stft frames", S.shape, "fps", round(fps, 3), "freq bins", len(f))

flux_all, flux = log_flux_bands(S, f, bands=DEFAULT_BANDS, scale=1000.0)
rms, energy_db, centroid = energy_and_centroid(S, f)
band_energy_map = band_energy(S, f, bands=DEFAULT_BANDS)

print("--- tempo candidates from full-band flux ---")
for c in tempo_candidates_acf(smooth(flux_all, 3), fps)[:8]:
    print("  bpm %.2f raw_ac %.3f weighted %.3f" % c)

print("--- tempo candidates from bass flux ---")
for c in tempo_candidates_acf(smooth(flux["bass"] + flux["sub"], 3), fps)[:8]:
    print("  bpm %.2f raw_ac %.3f weighted %.3f" % c)

print("--- tempo candidates from high flux ---")
for c in tempo_candidates_acf(smooth(flux["high"] + flux["highmid"], 3), fps)[:6]:
    print("  bpm %.2f raw_ac %.3f weighted %.3f" % c)

np.savez(
    ROOT / "analysis" / "features.npz",
    flux_all=flux_all,
    **{"flux_" + k: v for k, v in flux.items()},
    energy_db=energy_db,
    centroid=centroid,
    rms=rms,
    **{"be_" + k: v for k, v in band_energy_map.items()},
    fps=fps,
    t=t,
)

print("--- 5s energy overview (dB / low% / high%) ---")
step = int(5 * fps)
tot_e = sum(band_energy_map.values()) + 1e-12
for i in range(0, len(t), step):
    sl = slice(i, min(i + step, len(t)))
    db = float(np.mean(energy_db[sl]))
    lowp = float(np.sum(band_energy_map["sub"][sl] + band_energy_map["bass"][sl]) / np.sum(tot_e[sl]) * 100)
    hip = float(np.sum(band_energy_map["high"][sl] + band_energy_map["highmid"][sl]) / np.sum(tot_e[sl]) * 100)
    print("  %3d-%3ds  %.1f dB  low %4.1f%%  high %4.1f%%" % (int(t[sl][0]), int(t[sl][-1]), db, lowp, hip))