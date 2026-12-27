"""检查实际低频/高频起音峰的时间分布与相位漂移。"""
import os, numpy as np
from scipy import signal
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
d = np.load(os.path.join(ROOT, 'analysis/env.npz'))
fps = float(np.load(os.path.join(ROOT, 'analysis/features.npz'))['fps'])
env, eb, eh = d['env'], d['env_bass'], d['env_high']
period = float(d['period'])

def peaks(e, a, b, prom=0.25, dist=0.08):
    ia, ib = int(a * fps), int(b * fps)
    x = e[ia:ib]
    idx, props = signal.find_peaks(x, prominence=prom, distance=int(dist * fps))
    return [(ia + i) / fps for i in idx], props['prominences']

for label, a, b, e in [('bass', 46, 60, eb), ('high', 46, 60, eh), ('all', 46, 60, env)]:
    pts, pr = peaks(e, a, b, prom=0.2)
    print('---', label, '46-60s peaks:', len(pts))
    print('  ' + '  '.join('%.3f(%.2f)' % (p, v) for p, v in zip(pts, pr)))

# 相位漂移: 每 10s 对低频包络做梳状相位扫描
print('--- 每 10s 低频包络最优相位(绝对, s), 显示是否漂移 ---')
for a in range(20, 240, 10):
    b = min(240, a + 10)
    best = (0, 0)
    for ph in np.arange(0, period, 0.001):
        t0 = a + ((ph - a) % period)
        beats = np.arange(t0, b, period)
        idx = np.round(beats * fps).astype(int)
        idx = idx[(idx >= 0) & (idx < len(eb))]
        if len(idx) == 0: continue
        sc = float(np.mean(eb[idx]))
        if sc > best[0]: best = (sc, ph)
    print('  %3d-%3ds phase %.4f score %.3f' % (a, b, best[1], best[0]))