# -*- coding: utf-8 -*-
"""
场景模块骨架 (whatif: 假如xxxx 预设版), 复制到项目里改内容即可

  python scene_module.py probe                 出代表帧做构图核对
  python scene_module.py render 0 810          渲染帧区间, 供分区间并行
  python scene_module.py segments              打印每段起止帧核对
  python scene_module.py plan [进程数]         打印并行渲染的帧区间与逐区间命令
  python scene_module.py at <段号>:<拍号>      渲该拍的单帧全分辨率, 用于逐场审阅
  python scene_module.py stills <段号> [帧数]  该段等距抽若干帧拼一张长图
  python scene_module.py screen <屏号>         屏号反查幕号与场景函数, 不给屏号打全表

plan 不给进程数时取 scripts/resources.py 的建议, 导入不到就退回内置规则
每个区间要用独立的进程各跑各的, 不要用共享队列 (沙箱会拦命名管道)

配置优先取工程根的 theme.py (唯一配置源: 身份与署名, 时间网格, 画幅, 色板, 字体与字号,
段落与幕表), 取不到才用本文件顶部的回退常量; 单独把这个模板复制走也能跑.

段落边界有两种来源, 优先级从高到低
  1 temp/plan.json (由 scripts/timing.py 从屏文案表排出), 幕边界即段落边界
  2 theme.py 的 SEG_OF_DEMO 常量, 没有 theme.py 时用本文件顶部的同名回退常量
无论用哪一种, 渲染前都要跑一次 segments 打印起止帧核对

一个场景函数对应一幕, 不是一屏: 幕内有多屏时必须在函数内部用 sub(t) 取当前屏序再分支,
不分支的话同幕第二屏会被第一屏的画法整个盖掉, 上屏内容永远不出现, 而且不报错.

逐场审阅的顺序建议: 底板与环境光 -> 主体 -> 运动 -> 版面家具, 每一档先用 at 看一帧,
一段做完用 stills 抽多帧看时间轴, 最后才跑 probe 与全量渲染.
"""
import os
import sys
import json
import math

from PIL import Image

# 引擎脚本复制到工程 scripts/ 下, 而本文件按惯例放在工程根:
# 以 `python scene_module.py ...` 运行时 sys.path[0] 是工程根, 不含 scripts/,
# 不引导的话 import canvas 直接 ModuleNotFoundError, 全部子命令都起不来
_HERE = os.path.dirname(os.path.abspath(__file__))
_SCRIPTS = os.path.join(_HERE, "scripts")
if os.path.isdir(_SCRIPTS) and _SCRIPTS not in sys.path:
    sys.path.insert(0, _SCRIPTS)

import canvas as cv

# scripts/resources.py 是可选的, 单独把这个模板复制走也要能跑
try:
    import resources
except ImportError:
    resources = None

# ----------------------------------------------------------------- 配置来源
# 取值优先级: 工程根的 theme.py > 本文件下面的回退常量
# theme.py 在时它是唯一配置源: 身份与署名, 时间网格, 画幅, 色板, 字体与字号, 段落与幕表都从它取.
# 单独把这个模板复制走 (没有 theme.py) 也能跑, 此时用下面那批回退常量, 值等于 new_project.py 的缺省.
# new_project.py 生成工程时把 CLI 参数同时写进 theme.py 与这里的回退常量,
# 于是删掉 theme.py 之后工程仍然与 CLI 参数一致.
try:
    import theme as T
except ImportError:
    T = None


def tval(name, fallback):
    """theme.py 里有这个常量就取它的值, 取不到 (包括没有 theme.py) 就用回退值"""
    return getattr(T, name, fallback) if T is not None else fallback


# ----------------------------------------------------------------- 时间栅格与画幅 (回退值)
# 画面切点必须与配乐切点完全一致, 两者都从这里取值; 回退值与本预设 theme.py 缺省一致
BPM = 108.32
DUR = 59.823
FPS = 30
# 画幅: 16:9 是 1920x1080, 9:16 是 1080x1920, 1:1 是 1080x1080, 也可以给自定义偶数宽高;
# configure 覆盖 W/H 时数学原点 OX/OY 自动落到新画幅中点, 布局组件按短边比例重排
W, H = 1080, 1920
# 帧序列目录是 temp/frames_<前缀>
FRAME_PREFIX = "whatif"
# theme.py 存在时, 下面这批同名常量覆盖上面的回退值
BPM = tval("BPM", BPM)
DUR = tval("DUR", DUR)
FPS = tval("FPS", FPS)
W = tval("W", W)
H = tval("H", H)
FRAME_PREFIX = tval("FRAME_PREFIX", FRAME_PREFIX)
cv.configure(BPM=BPM, DUR=DUR, W=W, H=H, FPS=FPS,
             FRAMES=os.path.join("temp", "frames_" + FRAME_PREFIX))
BEAT, BAR = cv.BEAT, cv.BAR

# 切点栅格小节数回退值, 与 theme.py 的 SEG 小节口径一致; 末小节由片长派生
_BARS_FB = max(1, int(round(DUR / BAR)))
SEG = [k * BAR for k in (0, 8, 16, _BARS_FB)]
# 切点栅格优先取 theme.py, 取不到才用上面这份示例
SEG = [float(v) for v in tval("SEG", SEG)]
CUTS = SEG[1:]
cv.configure(CUTS=CUTS)

PLAN = os.path.join("temp", "plan.json")

# 可选的音频包络: 由 scripts/audio_env.py 导出, 元素取它可以跟着音乐实际强弱起伏, 而不是只跟拍号.
# 没有这个文件 (或还没导出), 或包络内容损坏时 ENV 为 None, 所有取用点都要先判空.
# 包络是按帧索引的, 帧率必须与导出时一致: check_fps 会核对并直接报错, 不会悄悄错位.
# 导入/解码/参数类异常以及缺文件/损坏类 AudioEnvError 在此降级为 None;
# check_fps 抛出的帧率不符异常照常上抛, 不在此处静默吞掉.
try:
    import audio_env
except ImportError as exc:
    print("[警告] 音频包络未加载, 元素不随包络起伏: %s" % exc, flush=True)
    ENV = None
else:
    try:
        ENV = audio_env.Env.load(os.path.join("temp", "score_env.npz"))
    except (OSError, ImportError, ValueError, KeyError, TypeError,
            audio_env.AudioEnvError) as exc:
        print("[警告] 音频包络未加载, 元素不随包络起伏: %s" % exc, flush=True)
        ENV = None
    else:
        ENV.check_fps(cv.FPS)

# 并行渲染进程数的内置回退规则: clamp(floor(逻辑核数 / WORKERS_DIV), 1, WORKERS_MAX)
# 上限 4 与本技能既有的并行渲染约定一致, 也见 scripts/resources.py
WORKERS_DIV = 4
WORKERS_MAX = 4

# 段落调度边界, 与音乐栅格 SEG 是两件事
# 没有 plan.json 时用这份演示值: 3 个场景函数对应 3 段; theme.py 的幕表优先
SEG_OF_DEMO = [0.0, SEG[1], SEG[2], DUR]
SEG_OF_DEMO = [float(v) for v in tval("SEG_OF_DEMO", SEG_OF_DEMO)]

# 每一幕的屏数, 要与 script.md 的屏数一致; 第 1 幕给 2 屏用来演示幕内多屏的屏序分支
# 有 temp/plan.json 时屏起点直接读它, 这份常量只在读不到时兜底; 兜底值必须与骨架
# SCENES 的屏数自洽 (标题幕 1, 地图幕 2, 声明幕 1), 实际片长幕屏数以 plan.json 为准
SCREEN_COUNT = [1, 2, 1]
SCREEN_COUNT = [max(1, int(v)) for v in tval("SCREEN_COUNT", SCREEN_COUNT)]

# ----------------------------------------------------------------- 调色板
# 回退色板与本预设 theme.py 战略沙盘色板一致; 换风格只改 theme.py 的色板段
ACC = tval("ACCENT_1", (232, 190, 92))
ACC2 = tval("ACCENT_2", (86, 196, 232))
ACC3 = tval("ACCENT_3", (94, 220, 150))
ACC4 = tval("ACCENT_4", (236, 92, 84))
TXT = tval("TEXT", (238, 240, 242))
DIM = tval("TEXT_DIM", (138, 148, 162))

# ----------------------------------------------------------------- 字体与字号
# 字体键必须存在于 scripts/canvas.py 的 FONT_PATH 表; 没有 theme.py 时用这批回退键与回退字号
FONT_TITLE = tval("FONT_TITLE", "cnb")
FONT_TEXT = tval("FONT_TEXT", "cnb")
FONT_MONO = tval("FONT_MONO", "mono")
FONT_MONO_REGULAR = tval("FONT_MONO_REGULAR", "monor")
SIZE_SUB = tval("SIZE_SUB", 46)
SIZE_EMPHASIS = tval("SIZE_EMPHASIS", 82)
SIZE_CAPTION = tval("SIZE_CAPTION", 42)
SIZE_NOTE = tval("SIZE_NOTE", 28)

# ----------------------------------------------------------------- 身份与署名
# 模板缺省不画署名; 用户要求署名时 (只在片尾卡出现) 从这里取文案, 不要另写一份
AUTHOR = tval("AUTHOR", "")
AUTHOR_URL = tval("AUTHOR_URL", "")
CREDIT_LINE = tval("CREDIT_LINE", "")
BYLINE = tval("BYLINE", "")


def setup():
    cv.ensure_bg(force=True,
                 top=tval("BG_TOP", (12, 16, 24)),
                 bot=tval("BG_BOT", (3, 5, 9)),
                 light=tval("BG_LIGHT", (18, 24, 36)))


def load_plan(path=None):
    """
    有 plan.json 就返回它的幕边界秒数组, 读不到或内容损坏就返回 None
    数组长度比幕数多 1, 末项是片尾.
    与 _plan_screens/_plan_screen_texts 同一套容错: plan.json 是 timing.py
    非原子写出的, 写一半被中断会留下截断 JSON, 这里不能让整条 traceback
    把场景模块的 import 打断 (那样 segments/plan/screen/render 全不可用)
    """
    path = path or PLAN
    if not os.path.exists(path):
        return None
    try:
        with open(path, encoding="utf-8") as f:
            p = json.load(f)
        starts = []
        for sc in p.get("scenes", []):
            screens = sc.get("screens") or []
            if screens:
                starts.append(float(screens[0]["t"]))
    except (OSError, ValueError, KeyError, TypeError):
        print("[警告] plan.json 读不到或内容损坏, 段落表退回 SEG_OF_DEMO 常量: %s"
              % path, flush=True)
        return None
    if not starts:
        return None
    dur = float(p.get("duration") or DUR)
    return starts + [dur]


SEG_OF = load_plan() or SEG_OF_DEMO


def caption(c, lb, k, text, color=TXT, size=SIZE_CAPTION, y=900.0):
    cv.caption(c, lb, k, text, color=color, size=size, y=y, kind=FONT_TEXT)


# ----------------------------------------------------------------- 段落
# 版图示意: 归一化坐标 (0..1), 每个板块是一个多边形; 只作剧情示意, 不是真实疆界.
# 每期把 LAND 换成自己的板块形状即可, 坐标始终相对版图框, 换画幅不用改.
LAND = {
    "north": [(0.30, 0.08), (0.72, 0.07), (0.76, 0.21), (0.28, 0.23)],
    "west":  [(0.08, 0.30), (0.46, 0.26), (0.50, 0.46), (0.44, 0.60), (0.12, 0.58), (0.06, 0.44)],
    "east":  [(0.50, 0.26), (0.86, 0.22), (0.92, 0.42), (0.88, 0.60), (0.50, 0.60), (0.48, 0.44)],
    "sea":   [(0.10, 0.64), (0.88, 0.62), (0.92, 0.80), (0.08, 0.82)],
}
BLOC_NAMES = {"north": "北欧", "west": "西欧", "east": "东欧", "sea": "海域"}
CAPITALS = {"west": (0.30, 0.44), "east": (0.72, 0.40), "north": (0.52, 0.15)}
# 每期可变文案一律从 theme.py 取, 下面回退值与 theme.py 缺省一致, 不在场景模块另写硬编码
HYPOTHESIS = tval("HYPOTHESIS", "假如整个欧洲突然统一成一个国家")
SUBTITLE = tval("SUBTITLE", "一夜之间, 边界从地图上消失")
DAY_TEXT = tval("DAY_TEXT", "第 22 天")
PHONE_TO = tval("PHONE_TO", "已转接至布鲁塞尔")
PHONE_META = tval("PHONE_META", "通话 00:12")
CAPTION_TEXT = tval("CAPTION_TEXT", "议会只差最后一票")
DISCLAIMER_LINES = tval("DISCLAIMER_LINES", [
    "本片为架空世界题材地图动画",
    "片中的国家组合, 外交对话, 议会票数, 席位安排及事件均为虚构, 不代表任何国家或机构的真实立场",
    "地图, 旗帜, 标记与线路仅作剧情示意, 不作为现实疆界, 领土归属或军事部署的依据",
])

TAG_TEXT = tval("TAG_TEXT", "架空推演")


def _bloc_color(name, accent, accent2, accent4, dim):
    """板块颜色映射: 西琥珀, 东赤红, 北青蓝, 海灰蓝"""
    return {"west": accent, "east": accent4, "north": accent2, "sea": dim}[name] if name in ("west", "east", "north") else dim


def _map_rect():
    """版图框四条边, 四边按画幅比例取"""
    return cv.W * 0.06, cv.H * 0.205, cv.W * 0.94, cv.H * 0.625


def _mp(rect, p):
    """归一化坐标映射到画幅坐标"""
    x0, y0, x1, y1 = rect
    return x0 + p[0] * (x1 - x0), y0 + p[1] * (y1 - y0)


def s_title(c, t):
    """假设开场卡: 第 1 拍落标签与标题, 第 3 拍落副标题, 第 5 拍落免责小字"""
    lb = t / BEAT
    cv.motes(c, t, 0.7)
    x0, y0, x1, y1 = _map_rect()
    # 底图隐约可见: 开场即让版图出现在卡片后面
    fa = cv.beat_on(lb, 0.5, 0.8)
    if fa > 0:
        for name in ("north", "west", "east", "sea"):
            pts = [_mp((x0, y0, x1, y1), p) for p in LAND[name]]
            col = _bloc_color(name, ACC, ACC2, ACC4, DIM)
            c.poly(pts, col, 0.16 * fa, outline=TXT, ow=1.0, oalpha=0.25 * fa)
    a = cv.beat_on(lb, 1.0, 0.7)
    if a > 0:
        imp = cv.impact(a)
        c.bloom((cv.W * 0.5, cv.H * 0.40), cv.W * 0.9, ACC, 0.16 * min(imp, 1.5) * a)
        size = cv.fit_size(HYPOTHESIS, cv.W * 0.84, kind=FONT_TITLE)
        c.text_cap((cv.W * 0.5, cv.H * 0.40), HYPOTHESIS, size, TXT, a, cap="center", halign="m",
                   kind=FONT_TITLE)
    b = cv.beat_on(lb, 3.0, 0.7)
    if b > 0:
        c.text((cv.W * 0.5, cv.H * 0.48), SUBTITLE, SIZE_SUB, ACC, b * 0.95,
               anchor="mm", kind=FONT_TEXT)
    tag = cv.beat_on(lb, 0.0, 0.5)
    if tag > 0:
        tw = cv.measure_width(TAG_TEXT, SIZE_NOTE, kind=FONT_MONO) + 44
        c.rrect((cv.W * 0.5 - tw * 0.5, cv.H * 0.28, cv.W * 0.5 + tw * 0.5, cv.H * 0.28 + 54), 12,
                fill=ACC, falpha=0.14 * tag, outline=ACC, ow=1.6, oalpha=0.9 * tag)
        c.text((cv.W * 0.5, cv.H * 0.28 + 27), TAG_TEXT, SIZE_NOTE, ACC, tag, anchor="mm", kind=FONT_MONO)
    caption(c, lb, 5.0, "架空世界地图推演 · 剧情纯属虚构", DIM, SIZE_NOTE, y=cv.H * 0.90)


def s_chart(c, t):
    """版图推演舞台: 本幕 2 屏, 第 1 屏是地图推演首态, 第 2 屏是推进后态; 免责声明卡由第三幕 s_disclaimer 负责"""
    k = act_of(t)
    u = t - SEG_OF[k]
    lb = u / BEAT
    cv.motes(c, t, 0.45)
    # 片头即显示合规角标
    tag = cv.beat_on(lb, 0.0, 0.5)
    if tag > 0:
        tw = cv.measure_width(TAG_TEXT, SIZE_NOTE - 4, kind=FONT_MONO) + 36
        c.rrect((cv.W - cv.margin_px() - tw, cv.H * 0.036, cv.W - cv.margin_px(), cv.H * 0.036 + 46), 10,
                fill=ACC, falpha=0.14 * tag, outline=ACC, ow=1.4, oalpha=0.85 * tag)
        c.text((cv.W - cv.margin_px() - tw * 0.5, cv.H * 0.036 + 23), TAG_TEXT, SIZE_NOTE - 4, ACC, tag,
               anchor="mm", kind=FONT_MONO)
    cv.section(c, t, "01", "版图推演", "架空示意 · 非真实疆界", ACC, appear=SEG_OF[k])
    rect = _map_rect()
    x0, y0, x1, y1 = rect
    pa = cv.beat_on(lb, 0.5, 0.8)
    if pa > 0:
        c.rrect((x0, y0, x1, y1), 16, fill=cv.PANEL, falpha=0.72 * pa,
                outline=cv.EDGE, ow=1.6, oalpha=0.95 * pa)
        # 经纬网格只作示意底纹
        for i in range(1, 4):
            yy = cv.lerp(y0, y1, i / 4.0)
            c.gline((x0 + 10, yy), (x1 - 10, yy), cv.EDGE, 1.0, 0.35 * pa, glow=0.0)
            xx = cv.lerp(x0, x1, i / 4.0)
            c.gline((xx, y0 + 10), (xx, y1 - 10), cv.EDGE, 1.0, 0.35 * pa, glow=0.0)
    # 版图逐块入场: 第 1 拍西与北, 第 2 拍东, 第 3 拍海域
    land_in = cv.beat_on(lb, 1.0, 0.9)
    if land_in > 0:
        for name, col, delay in (("west", ACC, 0.0), ("north", ACC2, 0.0), ("east", ACC4, 0.35),
                                 ("sea", DIM, 0.7)):
            a = cv.beat_on(lb, 1.0 + delay, 0.8)
            if a <= 0:
                continue
            pts = [_mp(rect, p) for p in LAND[name]]
            c.poly(pts, col, (0.42 if name != "sea" else 0.16) * a,
                   outline=TXT, ow=1.4, oalpha=0.55 * a)
            cx = sum(p[0] for p in LAND[name]) / len(LAND[name])
            cy = sum(p[1] for p in LAND[name]) / len(LAND[name])
            px, py = _mp(rect, (cx, cy))
            c.text((px, py), BLOC_NAMES[name], SIZE_NOTE, TXT, 0.85 * a, anchor="mm", kind=FONT_MONO)
    # 首都标记, 第 4 拍点亮
    ca = cv.beat_on(lb, 4.0, 0.6)
    if ca > 0:
        for name, pos in CAPITALS.items():
            px, py = _mp(rect, pos)
            col = ACC if name == "west" else (ACC2 if name == "north" else ACC4)
            c.bloom((px, py), 34, col, 0.5 * ca)
            c.disc((px, py), 7.0, col, ca)
    # 跨海线路, 第 6 拍开始生长
    la = cv.beat_on(lb, 6.0, 1.6)
    if la > 0:
        p0 = _mp(rect, CAPITALS["west"])
        p1 = _mp(rect, CAPITALS["east"])
        n = max(2, int(24 * cv.eo(la)))
        for i in range(n - 1):
            q0 = (cv.lerp(p0[0], p1[0], i / 24.0), cv.lerp(p0[1], p1[1], i / 24.0))
            q1 = (cv.lerp(p0[0], p1[0], (i + 1) / 24.0), cv.lerp(p0[1], p1[1], (i + 1) / 24.0))
            c.gline(q0, q1, ACC, 3.4, 0.9 * la, glow=1.0)
    # 天数计数 HUD: 第 2 拍入场
    da = cv.beat_on(lb, 2.0, 0.6)
    if da > 0:
        c.text((cv.W * 0.06, cv.H * 0.165), DAY_TEXT, SIZE_EMPHASIS, ACC, da, anchor="lm", kind=FONT_MONO)
    # 电话 HUD 卡片: 第 5 拍入场, 圆点随拍闪烁
    ha = cv.beat_on(lb, 5.0, 0.6)
    if ha > 0:
        hx0, hy0, hx1, hy1 = cv.W * 0.06, cv.H * 0.665, cv.W * 0.94, cv.H * 0.765
        c.rrect((hx0, hy0, hx1, hy1), 14, fill=cv.PANEL, falpha=0.82 * ha,
                outline=ACC, ow=1.6, oalpha=0.8 * ha)
        pulse = 0.55 + 0.45 * cv.pulse(t, 5.0)
        c.disc((hx0 + 34, (hy0 + hy1) * 0.5), 9.0, ACC, pulse * ha)
        c.text((hx0 + 62, (hy0 + hy1) * 0.5 - 6), PHONE_TO, SIZE_SUB, TXT, ha, anchor="lm", kind=FONT_TEXT)
        c.text((hx1 - 24, (hy0 + hy1) * 0.5), PHONE_META, SIZE_NOTE, ACC, 0.9 * ha, anchor="rm", kind=FONT_MONO)
    caption(c, lb, 8.0, CAPTION_TEXT, TXT, SIZE_CAPTION, y=cv.H * 0.86)
    ca2 = cv.beat_on(lb, 1.0, 0.8)
    if ca2 > 0:
        c.text((cv.W * 0.5, cv.H * 0.93), DISCLAIMER_LINES[0], SIZE_NOTE - 6, DIM,
               0.85 * ca2, anchor="mm", kind=FONT_TEXT)


def _disclaimer_card(c, lb):
    """免责声明卡: 满屏声明文字, 停留不少于 2.5 秒"""
    a = cv.beat_on(lb, 0.5, 0.8)
    if a <= 0:
        return
    w = cv.W * 0.82
    c.rrect((cv.W * 0.5 - w * 0.5, cv.H * 0.30, cv.W * 0.5 + w * 0.5, cv.H * 0.70), 18,
            fill=cv.PANEL, falpha=0.78 * a, outline=ACC, ow=1.8, oalpha=0.8 * a)
    c.text((cv.W * 0.5, cv.H * 0.345), "架空推演声明", SIZE_SUB, ACC, a, anchor="mm", kind=FONT_TITLE)
    for i, line in enumerate(DISCLAIMER_LINES):
        la = cv.beat_on(lb, 1.0 + 0.6 * i, 0.6)
        if la <= 0:
            continue
        size = cv.fit_size(line, w * 0.86, kind=FONT_TEXT, hi=SIZE_SUB)
        c.text((cv.W * 0.5, cv.H * 0.43 + i * cv.H * 0.062), line, size, TXT, la, anchor="mm", kind=FONT_TEXT)
    b = cv.beat_on(lb, 3.0, 0.8)
    if b > 0:
        c.text((cv.W * 0.5, cv.H * 0.635), "下期假设, 评论区见", SIZE_NOTE + 2, DIM, 0.9 * b, anchor="mm", kind=FONT_TEXT)


def s_disclaimer(c, t):
    """第三幕免责声明卡: 兜底配置下第三幕固定落这一屏, 声明文案取 theme.py 的 DISCLAIMER_LINES"""
    k = act_of(t)
    u = t - SEG_OF[k]
    lb = u / BEAT
    _disclaimer_card(c, lb)


SCENES = [s_title, s_chart, s_disclaimer]


def act_of(t):
    """
    时间 t 落在第几幕 (从 0 起); 区间左闭右开, pick 与 sub 都走这一套边界
    幕边界只来自 SEG_OF, 不要在这里另算一份
    """
    if t < SEG_OF[1]:
        return 0
    for j in range(len(SEG_OF) - 1):
        if SEG_OF[j] <= t < SEG_OF[j + 1]:
            return j
    return len(SEG_OF) - 2


def pick(t):
    """
    区间映射, 幕号取自 act_of
    区间写成左闭右开, 否则切点那一帧画的会是上一段
    """
    k = act_of(t)
    return SCENES[k] if k < len(SCENES) else SCENES[-1]


def _plan_screens():
    """读 temp/plan.json 的逐幕屏起点秒; 读不到或格式不对时返回 None"""
    if not os.path.exists(PLAN):
        return None
    try:
        with open(PLAN, encoding="utf-8") as f:
            p = json.load(f)
    except (OSError, ValueError):
        return None
    out = []
    for sc in p.get("scenes", []):
        try:
            ts = [float(s["t"]) for s in (sc.get("screens") or [])]
        except (KeyError, TypeError, ValueError):
            continue
        if ts:
            out.append(ts)
    return out or None


def screen_starts(k):
    """
    第 k 幕各屏的起点秒; 优先取 plan.json, 取不到就按该幕时长等分 SCREEN_COUNT[k]
    返回数组长度等于该幕屏数, 至少 1 项
    """
    sp = seg_span(k)
    if sp is None:
        return [0.0]
    ps = _plan_screens()
    if ps is not None and k < len(ps):
        return ps[k]
    n = max(1, int(SCREEN_COUNT[k]) if k < len(SCREEN_COUNT) else 1)
    a, b = sp
    return [a + (b - a) * i / n for i in range(n)]


def sub(t):
    """
    当前是这一幕的第几屏 (从 0 起), 一幕一屏时恒为 0

    一个场景函数对应一幕而不是一屏, 幕内多屏必须按它分支: 同幕第二屏不分支的话
    会被第一屏的画法整个盖掉, 上屏内容永远不出现, 而且不报错
    """
    n = 0
    for i, s in enumerate(screen_starts(act_of(t))):
        if t >= s:
            n = i
    return n


def cam(t):
    return cv.camera_settle(t, CUTS, amount=0.022, tau=0.5, drift=0.012)


def render(a, b):
    cv.render_range(pick, a, b, cam)


def print_segments():
    """
    逐段打印起止秒与起止帧, 差一段整片错位
    段数与 SCENES 长度不一致时必须先改到这里一致再渲染
    段表本身也在这里体检: 非单调或越过片长都是硬错误, 不体检的话会渲出空段或截断段
    """
    src = "temp/plan.json" if os.path.exists(PLAN) else "SEG_OF_DEMO 常量"
    print("段落来源: %s   共 %d 段, %d 个场景函数" % (src, len(SEG_OF) - 1, len(SCENES)))
    if not os.path.exists(PLAN):
        print("  [警告] 未读到 temp/plan.json, 幕边界按 SEG_OF_DEMO, 屏数按 SCREEN_COUNT 兜底等分; "
              "起工程或排程后应回写 plan.json", flush=True)
    if len(SEG_OF) - 1 != len(SCENES):
        print("  警告: 段数与场景函数个数不一致, SCENES 必须先改到与段落表一一对应", flush=True)
    for j in range(len(SEG_OF) - 1):
        if SEG_OF[j + 1] <= SEG_OF[j]:
            print("  错误: 段 %02d 的终点 %.3f 不大于起点 %.3f, 段表必须严格递增"
                  % (j, SEG_OF[j + 1], SEG_OF[j]), flush=True)
    if SEG_OF[-1] > cv.DUR + 1e-6:
        print("  错误: 段表终点 %.3f 秒越过片长 %.3f 秒, 先改段表或改时长"
              % (SEG_OF[-1], cv.DUR), flush=True)
    for j in range(len(SEG_OF) - 1):
        a, b = SEG_OF[j], SEG_OF[j + 1]
        print("  段 %02d  %.3f 到 %.3f 秒   帧 %d 到 %d   共 %d 帧"
              % (j, a, b, int(round(a * cv.FPS)), int(round(b * cv.FPS)),
                 int(round(b * cv.FPS)) - int(round(a * cv.FPS))))


def split_ranges(total, n):
    """
    把 [0, total) 均匀切成 n 段, 余数分给靠前的区间
    每段至少 1 帧, 不会出现空区间
    """
    n = max(1, min(int(n), max(1, int(total))))
    base, rem = divmod(int(total), n)
    out = []
    a = 0
    for i in range(n):
        size = base + (1 if i < rem else 0)
        out.append((a, a + size))
        a += size
    return out


def resolve_workers(explicit=None):
    """
    并行渲染进程数: 命令行给定优先, 其次取 scripts/resources.py 的建议
    导入不到 resources 时退回内置规则 clamp(floor(逻辑核数 / 4), 1, 4)
    返回 (进程数, 来源说明)
    """
    if explicit is not None:
        return max(1, int(explicit)), "命令行给定"
    if resources is not None:
        try:
            return max(1, int(resources.suggest_workers())), "resources.py 的建议"
        except Exception as e:
            why = "resources.py 调用失败 (%s)" % str(e)[:50]
    else:
        why = "没有导入到 resources.py"
    n = os.cpu_count() or 1
    return max(1, min(WORKERS_MAX, n // WORKERS_DIV)), "内置规则, %s" % why


def print_plan(explicit=None):
    """
    打印并行渲染的分工: 进程数, 每个进程的帧区间与帧数, 以及可直接复制的命令行
    进程数按 resources.py 的建议或命令行给定值取, 区间按 cv.nframes() 均匀切分
    """
    total = cv.nframes()
    workers, src = resolve_workers(explicit)
    ranges = split_ranges(total, workers)
    print("并行渲染进程数: %d   (%s)" % (len(ranges), src))
    print("总帧数 %d, 区间左闭右开, 拼起来正好是 [0, %d)" % (total, total))
    for i, (a, b) in enumerate(ranges):
        print("  区间 %02d  [%d, %d)   共 %d 帧" % (i, a, b, b - a))
    print("每个区间一条命令, 复制即可:")
    for a, b in ranges:
        print("  python scene_module.py render %d %d" % (a, b))
    print("提醒: 每个区间要用独立的进程各跑各的, 不要用共享队列"
          " (沙箱会拦命名管道, multiprocessing 直接 WinError 5)")
    print("提醒: 机器空闲时可以再提高进程数, 例如 python scene_module.py plan 8")


def seg_span(k):
    """第 k 段的 (起点秒, 终点秒); 段号越界时给出可用范围并返回 None"""
    if k < 0 or k + 1 >= len(SEG_OF):
        print("段号越界: %d, 可用范围是 0 到 %d" % (k, len(SEG_OF) - 2))
        return None
    return SEG_OF[k], SEG_OF[k + 1]


def shot_at(spec):
    """
    渲该拍的单帧全分辨率, spec 形如 3:1.5 (第 3 段第 1.5 拍)

    逐场实现时用它确认底板, 主体, 运动, 版面家具每一档的落点, 比整段渲一遍便宜得多
    """
    if ":" not in spec:
        print("用法: python scene_module.py at <段号>:<拍号>, 例如 3:1.5")
        return 2
    head, _, tail = spec.partition(":")
    try:
        k = int(head)
        beat = float(tail)
    except ValueError:
        print("段号要是整数, 拍号可以是小数: %s" % spec)
        return 2
    sp = seg_span(k)
    if sp is None:
        return 2
    t = sp[0] + beat * cv.BEAT
    if t >= sp[1]:
        print("警告: 第 %s 拍落在段尾之外 (段长 %.3f 拍), 渲的是段尾之前的内容"
              % (beat, (sp[1] - sp[0]) / cv.BEAT))
    frame = int(round(t * cv.FPS))
    os.makedirs("temp", exist_ok=True)
    path = os.path.join("temp", "at_%02d_%s.png" % (k, tail.replace(".", "p")))
    cv.audit_start()
    cv.render_frame(pick, t, cam(t)).save(path)
    cv.audit_report("单帧 段 %02d 第 %s 拍 (帧 %d)" % (k, beat, frame))
    cv.audit_stop()
    print("段 %02d 第 %s 拍 = %.3f 秒 = 第 %d 帧" % (k, beat, t, frame))
    print("wrote %s" % path)
    return 0


def stills(k, n=7, width=480):
    """
    该段等距抽 n 帧横向拼成一张长图, 用来看时间轴

    单帧看不出缓动对不对, 抽帧长图能把入场顺序与错帧一眼看完
    """
    sp = seg_span(k)
    if sp is None:
        return 2
    n = max(2, int(n))
    a, b = sp
    ts = [a + (b - a) * (i + 0.5) / n for i in range(n)]
    cv.audit_start()
    frames = [cv.render_frame(pick, t, cam(t)) for t in ts]
    cv.audit_report("抽帧长图 段 %02d" % k)
    cv.audit_stop()
    h = max(1, int(round(frames[0].height * width / float(frames[0].width))))
    sheet = Image.new("RGB", (width * n, h), (0, 0, 0))
    for i, im in enumerate(frames):
        sheet.paste(im.resize((width, h), Image.LANCZOS), (i * width, 0))
    os.makedirs("temp", exist_ok=True)
    path = os.path.join("temp", "stills_%02d.png" % k)
    sheet.save(path)
    print("段 %02d  %.3f 到 %.3f 秒, 等距抽 %d 帧" % (k, a, b, n))
    for i, t in enumerate(ts):
        print("  第 %d 格  第 %d 帧  %.3f 秒  段内第 %.2f 拍"
              % (i, int(round(t * cv.FPS)), t, (t - a) / cv.BEAT))
    print("wrote %s" % path)
    return 0


def screen_rows():
    """
    全局屏表: 从第 1 幕第 1 屏起跨幕连续编号, 每项含幕号, 幕内序, 起止秒与场景函数名
    屏起点来自 plan.json 或 SCREEN_COUNT 等分, 与 sub(t) 用的是同一份来源
    """
    rows = []
    n = 0
    for k in range(len(SEG_OF) - 1):
        ts = screen_starts(k)
        sp = seg_span(k)
        act_end = sp[1] if sp else cv.DUR
        fn = SCENES[k].__name__ if k < len(SCENES) else "?"
        for i, t in enumerate(ts):
            n += 1
            end = ts[i + 1] if i + 1 < len(ts) else act_end
            rows.append({"n": n, "act": k, "sub": i, "scene": fn,
                         "t0": t, "t1": end})
    return rows


def _plan_screen_texts():
    """从 plan.json 读每幕每屏的上屏文字; 读不到返回 None"""
    if not os.path.exists(PLAN):
        return None
    try:
        with open(PLAN, encoding="utf-8") as f:
            p = json.load(f)
    except (OSError, ValueError):
        return None
    out = []
    for sc in p.get("scenes", []):
        texts = []
        for s in (sc.get("screens") or []):
            texts.append(str(s.get("text", "") or ""))
        out.append(texts)
    return out or None


def print_screen(n=None):
    """
    屏号反查: 回答 第 N 屏属于哪一幕的哪一屏, 对应哪个场景函数

    全局屏号与幕号不是线性对应 (幕内屏数不均), 凭幕号往回推屏号是返工根源;
    改任何一屏之前先跑这条命令确认位置, 不要从验收表行号猜幕号
    """
    rows = screen_rows()
    texts = _plan_screen_texts()
    if n is not None and not (1 <= n <= len(rows)):
        print("屏号越界: %s, 可用范围是 1 到 %d" % (n, len(rows)))
        return 2
    fallback = not os.path.exists(PLAN)
    print("段落来源: %s   共 %d 屏" % ("temp/plan.json" if not fallback
                                       else "SCREEN_COUNT 等分", len(rows)))
    if fallback:
        print("  [警告] 未读到 temp/plan.json, 各幕按 SCREEN_COUNT 兜底等分; "
              "起工程或排程后应回写 plan.json", flush=True)
    hdr = "屏号 | 幕 | 幕内序 | 场景函数 | 起止秒 | 起止帧 | 屏文字"
    print(hdr)
    for r in rows:
        if n is not None and r["n"] != n:
            continue
        text = ""
        if texts is not None and r["act"] < len(texts) and r["sub"] < len(texts[r["act"]]):
            text = texts[r["act"]][r["sub"]]
        print("%4d | %2d | %3d | %s | %.3f 到 %.3f | %d 到 %d | %s"
              % (r["n"], r["act"] + 1, r["sub"] + 1, r["scene"],
                 r["t0"], r["t1"], int(round(r["t0"] * cv.FPS)),
                 int(round(r["t1"] * cv.FPS)) - 1, text))
    if n is not None:
        r = rows[n - 1]
        print("改这一屏就改 %s(), 渲染区间是帧 %d 到 %d, 重渲后对对应批次 --redo"
              % (r["scene"], int(round(r["t0"] * cv.FPS)),
                 int(round(r["t1"] * cv.FPS)) - 1))
    return 0


def main():
    mode = sys.argv[1] if len(sys.argv) > 1 else "probe"
    # plan 与 screen 只读表不画帧, 不必构建背景
    if mode == "plan":
        n = None
        if len(sys.argv) > 2:
            try:
                n = int(sys.argv[2])
            except ValueError:
                print("进程数必须是整数: %s" % sys.argv[2])
                sys.exit(2)
        print_plan(n)
        return
    if mode == "screen":
        n = None
        if len(sys.argv) > 2:
            try:
                n = int(sys.argv[2])
            except ValueError:
                print("屏号必须是整数: %s" % sys.argv[2])
                sys.exit(2)
        sys.exit(print_screen(n))
    setup()
    cv.configure(CUTS=SEG_OF[1:])
    if mode == "segments":
        print_segments()
        return
    if mode == "at":
        if len(sys.argv) < 3:
            print("用法: python scene_module.py at <段号>:<拍号>, 例如 3:1.5")
            sys.exit(2)
        sys.exit(shot_at(sys.argv[2]))
    if mode == "stills":
        k = 0
        n = 7
        if len(sys.argv) > 2:
            try:
                k = int(sys.argv[2])
            except ValueError:
                print("段号必须是整数: %s" % sys.argv[2])
                sys.exit(2)
        if len(sys.argv) > 3:
            try:
                n = int(sys.argv[3])
            except ValueError:
                print("帧数必须是整数: %s" % sys.argv[3])
                sys.exit(2)
        sys.exit(stills(k, n))
    if mode == "probe":
        print_segments()
        os.makedirs(os.path.join("temp", "probe"), exist_ok=True)
        # 试渲染也开字形审计: 代表帧只覆盖部分时刻, 但能把大部分缺字形问题提前暴露出来,
        # 比等到全量渲染完再发现便宜得多
        cv.audit_start()
        total = cv.nframes()
        for i in range(0, total, max(1, total // 24)):
            img = cv.render_frame(pick, i / cv.FPS, cam(i / cv.FPS))
            img.save(os.path.join("temp", "probe", "p%05d.png" % i))
            print("probe", i, flush=True)
        cv.audit_report("probe 代表帧")
        cv.audit_stop()
        return
    a = int(sys.argv[2]) if len(sys.argv) > 2 else 0
    b = int(sys.argv[3]) if len(sys.argv) > 3 else cv.nframes()
    print("将渲染 [%d, %d) 共 %d 帧" % (a, b, b - a), flush=True)
    render(a, b)


if __name__ == "__main__":
    main()
