"""基于 10ms dB 包络切分响/弱/静音状态段, 输出所有断点/停顿/门控段。"""
import os, json, numpy as np
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
d = np.load(os.path.join(ROOT, 'analysis/rms10ms.npz'))
t = d['t']; db = d['db'].copy()
# 30ms 滑动均值
k = 3
sm = np.convolve(db, np.ones(k) / k, mode='same')

def segments(mask, min_len=4):
    out = []; i = 0; n = len(mask)
    while i < n:
        if mask[i]:
            j = i
            while j < n and mask[j]: j += 1
            if j - i >= min_len: out.append((i, j))
            i = j
        else: i += 1
    return out

# 状态: LOUD(>-21) / MID(-36..-21) / LOW(-55..-36) / SIL(<-55)
def state(v):
    if v > -21: return 'LOUD'
    if v > -36: return 'MID'
    if v > -55: return 'LOW'
    return 'SIL'
st = [state(v) for v in sm]
segs = []; i = 0
while i < len(st):
    j = i
    while j < len(st) and st[j] == st[i]: j += 1
    segs.append([i, j, st[i], float(db[i:j].min()), float(db[i:j].max())])
    i = j
# 合并过短段(<=50ms)到前段以稳定
merged = []
for s in segs:
    if merged and (s[1] - s[0]) * 0.01 < 0.06:
        merged[-1][1] = s[1]; merged[-1][4] = max(merged[-1][4], s[4]); merged[-1][3] = min(merged[-1][3], s[3])
    else:
        merged.append(s)
print('状态段明细 (45-240s 内出现 SIL/LOW 或状态切换):')
print('起       止      时长  状态   dB范围')
for s in merged:
    a, b = s[0] * 0.01, s[1] * 0.01
    if b < 44: continue
    dur = b - a
    if s[2] in ('SIL', 'LOW') or dur >= 0.3:
        print('%6.2f  %6.2f  %5.2fs  %-4s  %.0f ~ %.0f' % (a, b, dur, s[2], s[3], s[4]))
with open(os.path.join(ROOT, 'analysis/state_segments.json'), 'w', encoding='utf-8', newline='\n') as fp:
    json.dump([[s[0] * 0.01, s[1] * 0.01, s[2]] for s in merged], fp, ensure_ascii=False, indent=2)
    fp.write('\n')