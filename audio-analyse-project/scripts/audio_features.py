#!/usr/bin/env python3
"""Shared spectral, energy, onset and tempo feature helpers."""

import numpy as np
from scipy import signal

DEFAULT_BANDS = {
    "sub": (20, 80),
    "bass": (80, 200),
    "lowmid": (200, 600),
    "mid": (600, 2500),
    "highmid": (2500, 6000),
    "high": (6000, 11025),
}


def stft_magnitude(x, sr, n_fft=2048, hop=256, nfft=None, boundary=None, padded=False):
    f, t, Z = signal.stft(
        x,
        fs=sr,
        nperseg=n_fft,
        noverlap=n_fft - hop,
        nfft=nfft or n_fft,
        boundary=boundary,
        padded=padded,
    )
    return f, t, np.abs(Z)


def db_power(p):
    return 10.0 * np.log10(np.asarray(p) + 1e-12)


def band_mask(f, lo, hi):
    return (f >= lo) & (f < hi)


def band_sum(P, f, lo, hi):
    return P[band_mask(f, lo, hi)].sum(axis=0)


def band_energy(P, f, bands=None):
    bands = bands or DEFAULT_BANDS
    return {k: np.sum(P[band_mask(f, lo, hi)] ** 2, axis=0) for k, (lo, hi) in bands.items()}


def energy_and_centroid(S, f):
    rms = np.sqrt(np.mean(S ** 2, axis=0))
    energy_db = 20.0 * np.log10(rms + 1e-9)
    centroid = np.sum(f[:, None] * S, axis=0) / (np.sum(S, axis=0) + 1e-9)
    return rms, energy_db, centroid


def positive_diff(x, axis=0):
    d = np.diff(x, axis=axis, prepend=np.take(x, [0], axis=axis))
    return np.maximum(d, 0.0)


def log_flux_bands(S, f, bands=None, scale=1000.0):
    bands = bands or DEFAULT_BANDS
    logS = np.log1p(scale * S)
    flux_all = positive_diff(logS, axis=1).sum(axis=0)
    flux = {}
    for name, (lo, hi) in bands.items():
        m = band_mask(f, lo, hi)
        flux[name] = positive_diff(logS[m], axis=1).sum(axis=0)
    return flux_all, flux


def spectral_flux_band(Z, f, lo, hi):
    p = (np.abs(Z[band_mask(f, lo, hi)]) ** 2).sum(axis=0)
    e = 10.0 * np.log10(p + 1e-7)
    d = np.diff(e, prepend=e[0])
    d[d < 0] = 0.0
    return d


def mel_filterbank(n_mels=128, fmin=30.0, fmax=16000.0, n_fft=2048, sr=44100):
    def hz2mel(v):
        return 2595.0 * np.log10(1.0 + v / 700.0)

    def mel2hz(v):
        return 700.0 * (10.0 ** (v / 2595.0) - 1.0)

    mels = np.linspace(hz2mel(fmin), hz2mel(fmax), n_mels + 2)
    hz = mel2hz(mels)
    bins = np.floor((n_fft + 1) * hz / sr).astype(int)
    fb = np.zeros((n_mels, n_fft // 2 + 1))
    for i in range(1, n_mels + 1):
        l, c, r = bins[i - 1], bins[i], bins[i + 1]
        if c == l:
            c = l + 1
        if r <= c:
            r = c + 1
        for k in range(l, c):
            fb[i - 1, k] = (k - l) / (c - l)
        for k in range(c, r):
            fb[i - 1, k] = (r - k) / (r - c)
    return fb


def mel_onset_strength(S, sr, hop, n_fft=2048, n_mels=128, baseline_s=0.2):
    fb = mel_filterbank(n_mels=n_mels, fmin=30.0, fmax=min(16000.0, sr / 2.0), n_fft=n_fft, sr=sr)
    M = fb @ S
    logM = 20.0 * np.log10(M + 1e-6)
    d = np.diff(logM, axis=1)
    d[d < 0] = 0.0
    flux = np.concatenate([[0.0], d.sum(axis=0)])
    frame_rate = sr / hop
    w = max(1, int(baseline_s * frame_rate))
    onset = np.maximum(0.0, flux - np.convolve(flux, np.ones(w) / w, mode="same"))
    return onset / (onset.max() + 1e-9), flux


def smooth(x, n):
    if n <= 1:
        return x
    k = np.hanning(n)
    k /= k.sum()
    return np.convolve(x, k, mode="same")


def moving_average(x, n):
    if n <= 1:
        return x
    return np.convolve(x, np.ones(n) / n, mode="same")


def frame_rms_envelope(x, sr, hop_s=0.01):
    hop = max(1, int(round(sr * hop_s)))
    nf = len(x) // hop
    env = np.sqrt(np.mean(np.asarray(x[:nf * hop], dtype=np.float64).reshape(nf, hop) ** 2, axis=1))
    t = (np.arange(nf) + 0.5) * hop / sr
    return t, env


def window_mean(x, tc, fps, half_s=0.02):
    a = max(0, int((tc - half_s) * fps))
    b = min(len(x), max(a + 1, int((tc + half_s) * fps)))
    return float(np.mean(x[a:b]))


def window_peak(env, fps, tc, pre_s=0.02, post_s=0.05):
    i0 = max(0, int((tc - pre_s) * fps))
    i1 = min(len(env), int((tc + post_s) * fps) + 1)
    return float(env[i0:i1].max()) if i1 > i0 else 0.0


def rms_at_time(x, sr, tc, half_s=0.02):
    a = int(max(0, tc - half_s) * sr)
    b = int(min(len(x), (tc + half_s) * sr))
    if b <= a:
        return 0.0
    return float(np.sqrt(np.mean(np.asarray(x[a:b], dtype=np.float64) ** 2)))


def band_onset_envelope(S, f, lo, hi, smooth_frames=5):
    m = band_mask(f, lo, hi)
    e = np.sqrt(np.sum(S[m] ** 2, axis=0))
    d = np.maximum(np.diff(e, prepend=e[0]), 0.0)
    if smooth_frames > 1:
        k = np.hanning(smooth_frames)
        k /= k.sum()
        d = np.convolve(d, k, mode="same")
    return d, e


def normalize_flux(flux, fps, baseline_s=0.5, percentile=99.0):
    x = np.maximum(flux, 0.0)
    k = max(1, int(fps * baseline_s))
    base = np.convolve(x, np.ones(k) / k, mode="same")
    y = np.maximum(x - base, 0.0)
    return y / (np.percentile(y, percentile) + 1e-9)


def tempo_candidates_acf(env, fps, lo_bpm=55, hi_bpm=220, top=12, prior_center=120.0, prior_sigma=0.9):
    e = env - env.mean()
    ac = np.correlate(e, e, mode="full")[len(e) - 1:]
    ac /= ac[0] + 1e-12
    lag_lo = int(fps * 60 / hi_bpm)
    lag_hi = int(fps * 60 / lo_bpm)
    lags = np.arange(lag_lo, lag_hi + 1)
    vals = ac[lags]
    prior = np.exp(-0.5 * ((np.log2(prior_center / (60 * fps / lags))) / prior_sigma) ** 2)
    w = vals * prior
    idx = np.argsort(w)[::-1][:top]
    return [(float(60 * fps / lags[i]), float(vals[i]), float(w[i])) for i in idx]


def fft_tempo_peak(env, fps, lo_bpm=90.0, hi_bpm=130.0, n_fft=1 << 21):
    x = env - env.mean()
    X = np.abs(np.fft.rfft(x, n=n_fft))
    freqs = np.fft.rfftfreq(n_fft, d=1.0 / fps)
    m = (freqs * 60 >= lo_bpm) & (freqs * 60 <= hi_bpm)
    f = freqs[m]
    p = X[m]
    i = int(np.argmax(p))
    if 0 < i < len(p) - 1:
        a, b, c = p[i - 1], p[i], p[i + 1]
        delta = 0.5 * (a - c) / (a - 2 * b + c)
    else:
        delta = 0.0
    return float((f[i] + delta * (f[1] - f[0])) * 60.0)


def grid_score(env, fps, bpm, t0, t1, window_s=0.018):
    period = 60.0 / bpm
    beats = np.arange(np.ceil(t0 / period) * period, t1, period)
    idx = np.round(beats * fps).astype(int)
    w = max(1, int(fps * window_s))
    L = len(env)
    scores = [env[max(0, i - w):min(L, i + w + 1)].max() for i in idx if 0 <= i < L]
    return float(np.mean(scores)) if scores else 0.0