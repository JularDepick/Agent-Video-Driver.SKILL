# -*- coding: utf-8 -*-
"""
工程唯一配置源: whatif (假如xxxx) 预设版

场景模块 (scene_module.py) 从这里取值, 它自己顶部的同名常量只是没有本文件时的回退,
所以改片只改这一处. 本文件是纯常量模块, 不 import 任何东西, 任何脚本都能安全 import.

输入只有 FPS, BPM, DUR, W, H, FRAME_PREFIX, 其余时间派生量跟着它们算.
起工程时 new_project.py 会按命令行与 preset.md 的默认值覆写这些输入常量与段落表.
"""

# ----------------------------------------------------------------- 身份与署名
# 改这里连带影响: 片尾卡的署名行与 credits.md 对外声明的作者; 模板默认不画, 要画时从这四个常量取文案.
AUTHOR = "JularDepick"
AUTHOR_URL = "https://github.com/JularDepick"
CREDIT_LINE = "JularDepick 出品"
BYLINE = "made by JularDepick"

# ----------------------------------------------------------------- 时间网格
# 改这里连带影响: 画面切点与配乐拍点共用这一条时间轴, 改 BPM 或 DUR 会让拍表, 配乐, 排程与全部帧作废.
# 默认使用模板自带 BGM audio/bgm/electrosouls.mp3 的 27 小节选段 (108.32 BPM, 约 59.82 秒); 实测拍表以 scripts/beats.py 为准.
FPS = 30
BPM = 108.32
DUR = 59.823
# 一拍秒数
BEAT = 60.0 / BPM
# 一小节秒数, 4/4 拍; 切点与段落边界一律对齐小节线
BAR = 4.0 * BEAT
# 整小节数, 给 scripts/timing.py 的 --bars 用; 片长不整除小节时它是就近取整
BARS = max(1, int(round(DUR / BAR)))
# 总帧数, 应与 cv.nframes() 一致
NFRAMES = int(round(DUR * FPS))

# ----------------------------------------------------------------- 画幅与排版空间
# 默认 9:16 竖屏 1080x1920; 换 16:9 横屏时版式代码按 cv.W, cv.H 的比例系数自动重排.
W, H = 1080, 1920
# 帧序列落在 temp/frames_<前缀>/n%05d.png; 换前缀等于换一套帧文件
FRAME_PREFIX = "whatif"

# ----------------------------------------------------------------- 色板 (战略沙盘)
# 底色三色: 渐变上端, 渐变下端, 亮场底板
BG_TOP = (12, 16, 24)
BG_BOT = (3, 5, 9)
BG_LIGHT = (18, 24, 36)
# 强调色: 琥珀 (主角或盟约), 青蓝 (中立或海域), 绿 (扩增或并入), 赤红 (对手)
ACCENT_1 = (232, 190, 92)
ACCENT_2 = (86, 196, 232)
ACCENT_3 = (94, 220, 150)
ACCENT_4 = (236, 92, 84)
# 正文与次级文字
TEXT = (238, 240, 242)
TEXT_DIM = (138, 148, 162)

# ----------------------------------------------------------------- 字体与字号
# 字体键必须存在于 scripts/canvas.py 的 FONT_PATH 表
FONT_TITLE = "cnb"
FONT_TEXT = "cnb"
FONT_MONO = "mono"
FONT_MONO_REGULAR = "monor"
# 副标题
SIZE_SUB = 46
# 幕内大字号
SIZE_EMPHASIS = 82
# 底部字幕
SIZE_CAPTION = 42
# 注释性小字
SIZE_NOTE = 28
TRACK_TITLE = 0.0
TRACK_CAPTION = 0.0

# ----------------------------------------------------------------- 段落与幕表
# SEG 是切点栅格 (秒): 首项 0, 末项等于片尾, 必须严格递增; 末项由 BARS 派生, 不与 DUR/BPM 脱节.
# SEG_OF_DEMO 是没有 temp/plan.json 时的段落调度表 (末项等于 DUR), 下面给三幕示例.
# SCREEN_COUNT 是每幕屏数, 要与 script.md 的屏数一致; 有 plan.json 时屏起点读它, 这份只兜底.
# 第三幕固定为免责声明卡, 兜底配置下该幕必须可达, 故末幕屏数至少 1.
SEG = [k * BAR for k in (0, 8, 16, BARS)]
SEG_OF_DEMO = [0.0, SEG[1], SEG[2], DUR]
SCREEN_COUNT = [1, 2, 1]

# ----------------------------------------------------------------- 本预设版式常量
# 每期可变文案: 起工程或换期只改这一段, scene_module.py 不另写硬编码
HYPOTHESIS = "假如整个欧洲突然统一成一个国家"
SUBTITLE = "一夜之间, 边界从地图上消失"
DAY_TEXT = "第 22 天"
PHONE_TO = "已转接至布鲁塞尔"
PHONE_META = "通话 00:12"
CAPTION_TEXT = "议会只差最后一票"
TAG_TEXT = "架空推演"

# 免责声明标准句式, 片尾声明卡与发布文案共用同一份, 不另写.
# DISCLAIMER 为完整句式; DISCLAIMER_LINES 是声明卡逐行排版, 两者口径必须一致.
DISCLAIMER = ("本片为架空世界题材地图动画. 片中的国家组合, 外交对话, 议会票数, 席位安排及事件均为虚构, "
              "不代表任何国家或机构的真实立场. 地图, 旗帜, 标记与线路仅作剧情示意, 不作为现实疆界, "
              "领土归属或军事部署的依据.")
DISCLAIMER_LINES = [
    "本片为架空世界题材地图动画",
    "片中国家组合, 外交对话, 议会票数, 席位安排及事件均为虚构, 不代表任何国家或机构的真实立场",
    "地图, 旗帜, 标记与线路仅作剧情示意, 不作为现实疆界, 领土归属或军事部署的依据",
]