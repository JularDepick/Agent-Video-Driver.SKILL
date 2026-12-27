#!/usr/bin/env python3
"""Shared onset peak detection and beat-grid fitting helpers."""

import numpy as np
from scipy import signal


def peak_times(env, fps, rel_height=0.2, distance_s=0.09, prominence_ratio=0.6, percentile=99.5):
    norm = env / (np.percentile(env, percentile) + 1e-12)
    idx, props = signal.find_peaks(
        norm,
        height=rel_height,
        distance=max(1, int(distance_s * fps)),
        prominence=rel_height * prominence_ratio,
    )
    return idx / fps, props["peak_heights"]


def circular_grid_fit(times, weights, period_lo, period_hi, step):
    times = np.asarray(times, dtype=np.float64)
    weights = np.asarray(weights, dtype=np.float64)
    best = (0.0, float(period_lo), 0.0)
    for period in np.arange(period_lo, period_hi, step):
        z = np.sum(weights * np.exp(2j * np.pi * times / period))
        strength = float(np.abs(z) / (weights.sum() + 1e-12))
        if strength > best[0]:
            phase = float((np.angle(z) / (2 * np.pi)) * period % period)
            best = (strength, float(period), phase)
    return best


def refine_linear_grid(times, weights, period, phase, outlier_s=0.02, iters=3):
    times = np.asarray(times, dtype=np.float64)
    weights = np.asarray(weights, dtype=np.float64)
    t0 = float(phase)
    n = np.round((times - t0) / period)
    keep = np.ones(len(times), dtype=bool)
    coef = np.array([t0, period])
    resid = times - (t0 + period * n)
    for _ in range(iters):
        if keep.sum() < 2:
            break
        A = np.vstack([np.ones(keep.sum()), n[keep]]).T
        coef, *_ = np.linalg.lstsq(A, times[keep], rcond=None)
        resid = times - (coef[0] + coef[1] * n)
        keep = np.abs(resid) < outlier_s
    return float(coef[0]), float(coef[1]), keep, resid


def build_grid(t0, period, duration, start=0.0):
    k0 = int(np.floor((start - t0) / period))
    ks = []
    ts = []
    k = k0
    while t0 + k * period < duration:
        tt = t0 + k * period
        if tt >= start:
            ks.append(k)
            ts.append(tt)
        k += 1
    return k0, np.asarray(ks, dtype=int), np.asarray(ts, dtype=np.float64)


def fit_eighth_grid(hat, snare, fps, duration, search=(0.2750, 0.2790, 0.00001), region=(45.0, 235.0), outlier_s=0.02):
    hat = hat / (np.percentile(hat, 99.5) + 1e-12)
    snare = snare / (np.percentile(snare, 99.5) + 1e-12)
    hi = 0.5 * hat + 0.5 * snare
    pt, ph = peak_times(hi, fps, rel_height=0.30, distance_s=0.10, prominence_ratio=0.6, percentile=99.5)
    m = (pt > region[0]) & (pt < region[1])
    pt, ph = pt[m], ph[m]
    score, period, phase = circular_grid_fit(pt, ph, *search)
    t0, period, keep, resid = refine_linear_grid(pt, ph, period, phase, outlier_s=outlier_s)
    k0, ks, ts = build_grid(t0, period, duration, start=0.0)
    return {
        "score": score,
        "t0": t0,
        "period": period,
        "k0": k0,
        "ks": ks,
        "ts": ts,
        "kept_peaks": int(keep.sum()),
        "median_residual_ms": float(np.median(np.abs(resid[keep])) * 1000.0) if keep.any() else None,
    }


def phase_histogram(times, period, bins=24):
    ph = (np.asarray(times) % period) / period
    hist, _ = np.histogram(ph, bins=bins, range=(0.0, 1.0))
    return hist