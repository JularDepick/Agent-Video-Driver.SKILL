# -*- coding: utf-8 -*-
"""
工程唯一配置源: <预设id> 预设版骨架

复制本文件到 templates/<预设id>/theme.py 后按体裁改色板与字号;
下面带锚点的常量行必须保留原写法, new_project.py 靠它们写入命令行与预设默认值.
"""

# ----------------------------------------------------------------- 身份与署名
AUTHOR = "JularDepick"
AUTHOR_URL = "https://github.com/JularDepick"
CREDIT_LINE = "JularDepick 出品"
BYLINE = "made by JularDepick"

# ----------------------------------------------------------------- 时间网格 (锚点行, 只改数值)
FPS = 30
BPM = 100.0
DUR = 60.0
BEAT = 60.0 / BPM
BAR = 4.0 * BEAT
BARS = max(1, int(round(DUR / BAR)))
NFRAMES = int(round(DUR * FPS))

# ----------------------------------------------------------------- 画幅与排版空间 (锚点行)
W, H = 1920, 1080
FRAME_PREFIX = "proj"

# ----------------------------------------------------------------- 色板
BG_TOP = (9, 17, 35)
BG_BOT = (2, 4, 9)
BG_LIGHT = (8, 19, 38)
ACCENT_1 = (56, 225, 255)
ACCENT_2 = (255, 201, 60)
ACCENT_3 = (77, 255, 184)
ACCENT_4 = (255, 77, 157)
TEXT = (234, 242, 255)
TEXT_DIM = (122, 142, 178)

# ----------------------------------------------------------------- 字体与字号
FONT_TITLE = "cnb"
FONT_TEXT = "cnb"
FONT_MONO = "mono"
FONT_MONO_REGULAR = "monor"
SIZE_SUB = 42
SIZE_EMPHASIS = 64
SIZE_CAPTION = 36
SIZE_NOTE = 30
TRACK_TITLE = 0.0
TRACK_CAPTION = 0.0

# ----------------------------------------------------------------- 段落与幕表 (锚点行)
# SEG 末项由 BARS 派生, 等于片尾, 不与 DUR/BPM 脱节.
SEG = [k * BAR for k in (0, 4, 8, 12, BARS)]
SEG_OF_DEMO = [0.0, SEG[1], SEG[2], DUR]
SCREEN_COUNT = [1, 1, 1]