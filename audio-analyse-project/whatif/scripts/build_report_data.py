"""生成段落统计与逐小节表(报告四数据源)。输出 analysis/sections.json 与 analysis/bar_table.md。"""
import os, csv, json, numpy as np
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
# 网格参数实际读取 analysis/grid.npz 键 t0, T8 (单位秒), 不在此处写死;
# 拟合质量 score(集中度), median_residual_ms(残差中位), kept_peaks(起音峰数) 一并落盘到 grid_summary.json.
_g = np.load(os.path.join(ROOT, 'analysis/grid.npz'))
T8 = float(_g['T8']); T0 = float(_g['t0']); BAR = 8 * T8
GRID_SUMMARY = {
    't0_s': T0,
    'T8_s': T8,
    'bar_s': BAR,
    'score': float(_g['score']) if 'score' in _g else None,
    'median_residual_ms': float(_g['median_residual_ms']) if 'median_residual_ms' in _g else None,
    'kept_peaks': int(_g['kept_peaks']) if 'kept_peaks' in _g else None,
}
def bt(b): return T0 + b * BAR
with open(os.path.join(ROOT, 'analysis/beat_eighths.csv'), encoding='utf-8', newline='') as fp:
    rows = list(csv.DictReader(fp))
d10 = np.load(os.path.join(ROOT, 'analysis/rms10ms.npz')); t10 = d10['t']; db10 = d10['db']

S = [
 ('S01', '前奏·极弱淡入', 'M1 极弱前奏', 0, 4),
 ('S02', '引子·低音铺垫', 'M2 引子铺垫', 4, 16),
 ('S03', '预副·高频抽离', 'M2 引子铺垫', 16, 20),
 ('S04', '过门·渐弱蓄力', 'M3 首次爆发', 20, 21),
 ('S05', '主段一·首次爆发', 'M3 首次爆发', 21, 36),
 ('S06', '惯性过渡·小节奏停', 'M4 门控间奏与重建', 36, 37),
 ('S07', '间奏·门控低音', 'M4 门控间奏与重建', 37, 41),
 ('S08', '重建爬升·最后一拍回落', 'M4 门控间奏与重建', 41, 45),
 ('S09', '主段二·二次爆发', 'M5 二次爆发与抽离回升', 45, 52),
 ('S10', '过渡·低频抽离', 'M5 二次爆发与抽离回升', 52, 53),
 ('S11', '抽离段一·高频律动', 'M5 二次爆发与抽离回升', 53, 58),
 ('S12', '蓄力回升·整拍门控', 'M5 二次爆发与抽离回升', 58, 59),
 ('S13', '主段三·三次爆发', 'M6 主高潮部', 59, 65),
 ('S14', '停顿小节·余韵悬停', 'M6 主高潮部', 65, 66),
 ('S15', '主段四·长高潮', 'M6 主高潮部', 66, 81),
 ('S16', '断崖回落', 'M6 主高潮部', 81, 82),
 ('S17', '回升·整拍门控', 'M6 主高潮部', 82, 83),
 ('S18', '主段五·延续', 'M6 主高潮部', 83, 86),
 ('S19', '变奏·门控切分', 'M6 主高潮部', 86, 88),
 ('S20', '稳定回归', 'M6 主高潮部', 88, 90),
 ('S21', '抽离段二·高频律动', 'M7 尾声抽离与静默', 90, 98),
 ('S22', '短暂回归', 'M7 尾声抽离与静默', 98, 100),
 ('S23', '过渡与抽离段三', 'M7 尾声抽离与静默', 100, 104),
 ('S24', '完全静默', 'M7 尾声抽离与静默', 104, 105),
 ('S25', '静默后重建', 'M8 终章重建与收尾', 105, 106),
 ('S26', '终段·硬切收尾', 'M8 终章重建与收尾', 106, 108.2),
]
def eighths_rows(a, b):
    out = []
    for r in rows:
        tt = float(r['t'])
        if bt(a) - 0.01 <= tt < bt(b) - 0.01: out.append(r)
    return out
def stats(a, b):
    t0 = bt(a); t1 = 240.04 if b >= 108.1 else min(240.04, bt(b))
    m = (t10 >= t0) & (t10 < t1)
    mean_db = float(np.mean(db10[m])); max_db = float(np.max(db10[m])); min_db = float(np.min(db10[m]))
    rr = eighths_rows(a, min(b, 108.33))
    low = np.mean([float(r['low_frac']) for r in rr]) * 100 if rr else 0
    high = np.mean([float(r['high_frac']) for r in rr]) * 100 if rr else 0
    side = np.mean([float(r['side_ratio']) for r in rr]) if rr else 0
    rmsbar = np.mean([float(r['rms_db']) for r in rr]) if rr else 0
    return dict(t0=round(t0, 3), t1=round(t1, 3), dur=round(t1 - t0, 3), mean_db=round(mean_db, 1), peak_db=round(max_db, 1), min_db=round(min_db, 1),
                low_pct=round(float(low), 1), high_pct=round(float(high), 1), side=round(float(side), 2), bar_rms_db=round(float(rmsbar), 1), n_eighth=len(rr))
sections = []
print('code name | bars(1-based) | start-end | dur | meanDB peak min | low% high% side')
for code, name, macro, a, b in S:
    st = stats(a, b)
    b1 = a + 1; b2 = min(108, int(np.ceil(b)))
    rec = dict(code=code, name=name, macro=macro, bar_start=b1, bar_end=b2, **st)
    sections.append(rec)
    print('%s %-12s | %3d-%3d | %7.2f-%7.2f | %6.2f | %5.1f %5.1f %6.1f | %4.1f %4.1f %4.2f' % (code, name, b1, b2, st['t0'], st['t1'], st['dur'], st['mean_db'], st['peak_db'], st['min_db'], st['low_pct'], st['high_pct'], st['side']))
with open(os.path.join(ROOT, 'analysis/sections.json'), 'w', encoding='utf-8', newline='\n') as fp:
    json.dump(sections, fp, ensure_ascii=False, indent=2)
    fp.write('\n')
with open(os.path.join(ROOT, 'analysis/grid_summary.json'), 'w', encoding='utf-8', newline='\n') as fp:
    json.dump(GRID_SUMMARY, fp, ensure_ascii=False, indent=2)
    fp.write('\n')

# 逐小节表
def level_tag(v):
    if v < -90: return '静默'
    if v <= -32: return '极弱'
    if v <= -25: return '弱'
    if v <= -20: return '中'
    if v <= -17: return '中强'
    if v <= -15: return '强'
    return '极强'
notes = {
 0:'淡入起点', 4:'8.86s 第一记落点', 16:'高频抽离起点', 20:'渐弱至 45.9s, 46.02s 逆转蓄力', 21:'首次 Drop 落点; 47.69-47.90s 拍内小停顿',
 36:'81.47s 收窄', 37:'门控低音起点', 41:'88.63s 回升落点', 44:'98.64-99.69s 抽离回落', 45:'二次 Drop 落点',
 48:'108.05-108.54s 末拍休止', 52:'116.39s 低频抽离', 53:'高频律动起点', 55:'122.1s 起节奏加密',
 56:'124.1s 起断奏; 125.0-125.9s 断续; 126.1s 后泄气', 57:'126.3-128.5s 泄气渐弱', 58:'四连整拍门控蓄力',
 59:'三次 Drop 落点', 61:'136.88-137.40s 末拍休止', 62:'137.40-139.59s 整拍门控变奏; 139.59s 回归', 65:'144.9s 切断, 余韵至 146.2s', 66:'146.23s 长高潮起点',
 69:'末拍微停 154.81-155.13s', 71:'末拍微停 158.75-159.53s', 73:'末拍微停 163.47-163.99s', 75:'末拍微停 167.85-168.37s', 77:'末拍微停 172.41-172.87s',
 81:'179.75s 断崖回落', 82:'四连整拍门控回升', 83:'183.90s 落点', 85:'189.88s 切断', 86:'四连整拍门控 + 192.78-193.97s 续奏',
 87:'194.0-195.0s 空拍', 88:'194.98s 回归', 89:'199.1s 末拍回落', 90:'199.41s 抽离段二起点', 98:'217.13s 回归落点',
 100:'221.56s 强拍回归, 222.70s 抽离', 104:'230.49-232.44s 数码静默', 105:'232.47s 从静默重建',
 106:'234.86s 终段落点', 107:'239.50s 硬切, 至 240.04s 为静默'}
lines = ['| 小节 | 起点(s) | 终点(s) | 段落 | 平均电平 dBFS(档位) | 频段占比 | 事件标注 |', '|:---:|:---:|:---:|:---:|:---:|:---:|:---:|']
for b in range(108):
    rr = [r for r in rows if int(r['k']) // 8 == b]
    t0 = bt(b); t1 = min(240.04, bt(b + 1))
    m = (t10 >= t0) & (t10 < t1)
    v = float(np.mean(db10[m]))
    lowp = float(np.mean([float(r['low_frac']) for r in rr]) * 100)
    highp = float(np.mean([float(r['high_frac']) for r in rr]) * 100)
    lv = level_tag(v)
    sec = next((s[0] for s in S if s[3] <= b < s[4]), '')
    # 事件: 若在小节内的微停小节整行标注, 其余用 notes
    note = notes.get(b, '')
    print_row = '| %d | %.2f | %.2f | %s | %.1f(%s) | 低频 %d%% / 高频 %d%% | %s |' % (b + 1, bt(b), min(240.04, bt(b + 1)), sec, v, lv, round(lowp), round(highp), note)
    lines.append(print_row)
with open(os.path.join(ROOT, 'analysis/bar_table.md'), 'w', encoding='utf-8', newline='\n') as fp:
    fp.write('\n'.join(lines) + '\n')
print('bar table rows', len(lines) - 2)