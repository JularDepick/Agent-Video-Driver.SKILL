# -*- coding: utf-8 -*-
"""
工程唯一配置源 (vke 预设版): Vibe 知识大赏类 PPT 知识讲解片的默认配置

场景模块 (scene_module.py) 从这里取值, 它自己顶部的同名常量只是没有本文件时的回退,
所以改片只改这一处: 要改的都在下面六段里, 段头写明了改它会连带影响什么.

本文件是纯常量模块, 不 import 任何东西 (不碰 PIL, numpy, canvas),
任何脚本都能安全 import 它而不引入依赖.

输入只有 BPM, DUR, FPS, W, H, FRAME_PREFIX 这几项,
其余的时间派生量 (BEAT, BAR, BARS, NFRAMES) 都跟着它们算, 改了输入不用手改派生值.
"""

# ----------------------------------------------------------------- 身份与署名
# 改这里连带影响: 片尾卡的署名行, 四角 HUD 的作者行, 以及 credits.md 对外声明的作者.
# 是否在片内出现署名由用户决定, 模板默认不画; 要画时从这四个常量取文案, 不要另写一份.
AUTHOR = "JularDepick"
AUTHOR_URL = "https://github.com/JularDepick"
CREDIT_LINE = "JularDepick 出品"
BYLINE = "made by JularDepick"

# ----------------------------------------------------------------- 时间网格
# 改这里连带影响: 画面切点与配乐拍点共用这一条时间轴, 改 BPM 或 DUR 会让拍表, 配乐,
# 排程与全部已渲染帧作废 (连带代价见 SKILL.md 的代价表), 交付前不要动.
# vke 默认: 112.91 BPM, 159.895 秒 = 模板自带 BGM audio/bgm/we-never.mp3 (We Never) 整首; 改片只改此处或新工程参数.
# 分析数据按 76 个索引小节计, 首尾为残段; 下面 BARS 按片长就近取整, 供 timing.py 的 --bars 使用.
FPS = 30
BPM = 112.91
DUR = 159.895
# 一拍秒数
BEAT = 60.0 / BPM
# 一小节秒数, 4/4 拍; 切点与段落边界一律对齐小节线
BAR = 4.0 * BEAT
# 整小节数, 给 scripts/timing.py 的 --bars 用; 片长不整除小节时它是就近取整
BARS = max(1, int(round(DUR / BAR)))
# 总帧数, 应与 cv.nframes() 一致
NFRAMES = int(round(DUR * FPS))

# ----------------------------------------------------------------- 画幅与排版空间
# 改这里连带影响: 画布尺寸 (configure 会重算数学原点), 四角安全边距, 字幕高度与底部进度线
# 高度都按短边比例重排, 所以换画幅不用改版式代码.
# vke 默认 16:9 横屏 1920x1080.
W, H = 1920, 1080
# 帧序列落在 temp/frames_<前缀>/n%05d.png; 换前缀等于换一套帧文件, 合成与验收要跟着换
FRAME_PREFIX = "proj"

# ----------------------------------------------------------------- 色板
# vke 预设默认: 深蓝黑底, 柔青主色, 琥珀次色, 薄荷正向色, 柔玫瑰警示色, 米白正文.
# 换配色时底色三色与四个强调色一起换, 换完写进分镜表与 STYLE.md.
# 色值一律 (R, G, B) 三元组, 每个分量 0 到 255.
BG_TOP = (9, 17, 35)
BG_BOT = (2, 4, 9)
BG_LIGHT = (8, 19, 38)
ACCENT_1 = (110, 216, 245)
ACCENT_2 = (242, 196, 107)
ACCENT_3 = (123, 224, 176)
ACCENT_4 = (242, 124, 154)
TEXT = (242, 232, 216)
TEXT_DIM = (138, 152, 178)

# ----------------------------------------------------------------- 字体与字号
# 改这里连带影响: 所有上屏文字. 字体键必须存在于 scripts/canvas.py 的 FONT_PATH 表,
# 写了表里没有的键会在渲染前直接抛 KeyError; 缺字形的字会按 canvas 的回退链换字体, 不报错.
FONT_TITLE = "cnb"
FONT_TEXT = "cnb"
FONT_MONO = "mono"
FONT_MONO_REGULAR = "monor"
SIZE_SUB = 42
SIZE_EMPHASIS = 64
SIZE_CAPTION = 36
SIZE_NOTE = 30
# 英文副字幕字号
SIZE_CAPTION_EN = 26
TRACK_TITLE = 0.0
TRACK_CAPTION = 0.0

# ----------------------------------------------------------------- 段落与幕表
# 段落数必须与 scene_module.py 的 SCENES 一一对应.
# SEG 是切点栅格 (秒): 首项 0, 末项等于片尾, 必须严格递增; 末项由 BARS 派生, 不与 DUR/BPM 脱节.
SEG = [k * BAR for k in (0, 3, 7, 11, 15, 21, 27, 33, 38, 43, BARS)]
SEG_OF_DEMO = [0.0, SEG[1], SEG[2], DUR]
SCREEN_COUNT = [1, 2, 1]