"""逐秒结构扫描: 输出每秒 RMS、低/高频能量占比、通量密度, 用于定位段落边界。"""
import os, numpy as np
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
d = np.load(os.path.join(ROOT, 'analysis/features.npz'))
fps = float(d['fps']); t = d['t']
edb = d['energy_db']; flux = d['flux_all']
be = {k[3:]: d[k] for k in d.files if k.startswith('be_')}
tot = sum(be.values()) + 1e-12
low_frac = (be['sub'] + be['bass']) / tot
high_frac = (be['high'] + be['highmid']) / tot
mid_frac = (be['lowmid'] + be['mid']) / tot

def stat(a, b):
    m = (t >= a) & (t < b)
    if not m.any(): return None
    e = edb[m]
    # 帧能量均值(dB域近似)与峰值
    return float(np.mean(e)), float(np.max(e)), float(np.mean(low_frac[m]) * 100), float(np.mean(mid_frac[m]) * 100), float(np.mean(high_frac[m]) * 100), float(np.mean(flux[m]))

print('sec | meanDB peakDB | low% mid% high% | flux')
for s in range(0, 240):
    r = stat(s, s + 1)
    bar = '#' * int(max(0, (r[0] + 70) / 1.5))
    print('%3d | %6.1f %6.1f | %4.1f %4.1f %4.1f | %5.1f %s' % (s, r[0], r[1], r[2], r[3], r[4], r[5], bar))