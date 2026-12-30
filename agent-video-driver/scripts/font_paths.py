# -*- coding: utf-8 -*-
"""
字体路径表的唯一来源

渲染 (canvas) 与两处体检 (check_text 字形体检, check_layout 版面体检) 必须共用同一张表:
体检的字体表与渲染的字体表不是一份时, 会出现"体检报缺字形, 渲染其实正常"或反过来的
假警报, 而这类分歧无法从成片上判断, 排查成本很高.

键名 (字体键) 是全项目的约定, 写进 theme.py 与场景模块的就是这几个:
    cnb    中文粗体, 主标题与强调文字
    cn     中文常规, 正文与字幕
    mono   等宽粗体, 数字读数与代码
    monor  等宽常规, 次要标注

字形回退链在 canvas.FALLBACK: 中文字体常常缺上下标与数学符号而等宽字体有, 等宽字体
缺中文而中文字体有, 所以两边互相回退. 新增字体键时别忘了在 canvas.FALLBACK 里补一条.

跨平台时不要改这个文件, 跑 `python scripts/fonts.py --script` 拿探测结果, 把输出接到
canvas.FONT_PATH 上 (theme.py 里的 FONT_* 字体键也要一起对齐).
"""

import os

# 缺省按 Windows 系统字体目录解析. 这些路径在 Linux 与 macOS 上通常不存在,
# default_paths() 会按平台探测常见安装路径回退; 探测不到的键保留典型候选路径,
# 由 missing_keys() 在启动校验时提前报清楚, 不拖到首个字形调用才抛 OSError.
DEFAULT_FONTS = {
    "cnb": r"C:\Windows\Fonts\msyhbd.ttc",
    "cn": r"C:\Windows\Fonts\msyh.ttc",
    "mono": r"C:\Windows\Fonts\consolab.ttf",
    "monor": r"C:\Windows\Fonts\consola.ttf",
}

# 非 Windows 各字体键的候选文件名, 与 fonts.py 的 WANTED 同序
_NIX_CANDIDATES = {
    "cnb": ("NotoSansCJK-Bold.ttc", "NotoSansSC-Bold.otf", "wqy-microhei.ttc",
            "PingFangSC-Semibold.otf"),
    "cn": ("NotoSansCJK-Regular.ttc", "NotoSansSC-Regular.otf", "wqy-microhei.ttc",
           "PingFangSC-Regular.otf"),
    "mono": ("NotoSansMono-Bold.ttf", "Menlo-Bold.ttf", "DejaVuSansMono-Bold.ttf"),
    "monor": ("NotoSansMono-Regular.ttf", "Menlo-Regular.ttf", "DejaVuSansMono.ttf"),
}

_NIX_DIRS = ("/usr/share/fonts", "/usr/local/share/fonts",
             os.path.expanduser("~/.fonts"), os.path.expanduser("~/.local/share/fonts"),
             "/Library/Fonts", "/System/Library/Fonts")


def _nix_font_index():
    """扫描非 Windows 常见字体目录 (含子目录), 返回 {小写文件名: 完整路径}"""
    index = {}
    for d in _NIX_DIRS:
        if not os.path.isdir(d):
            continue
        for root, _dirs, files in os.walk(d):
            for fn in files:
                index.setdefault(fn.lower(), os.path.join(root, fn))
    return index


def _nix_defaults():
    """非 Windows 平台缺省表: 各键取第一个在常见目录及其子目录里存在的候选; 都没有时给典型路径"""
    index = _nix_font_index()
    out = {}
    for key, pats in _NIX_CANDIDATES.items():
        hit = None
        for pat in pats:
            hit = index.get(pat.lower())
            if hit is not None:
                break
        out[key] = hit or os.path.join(_NIX_DIRS[0], pats[0])
    return out


def default_paths():
    """按当前平台取缺省字体表: Windows 用 DEFAULT_FONTS, 其余平台探测常见安装路径"""
    if os.name == "nt":
        return dict(DEFAULT_FONTS)
    return _nix_defaults()

# 字形回退链: 某个字体键缺字形时按表里的顺序往后试.
# 写成一份而不是各处各写, 是为了让"新增字体键"只改一处.
FALLBACK = {
    "mono": ("cnb", "cn"),
    "monor": ("cn", "cnb"),
    "cnb": ("monor", "mono"),
    "cn": ("monor", "mono"),
}

# 四个字体键各自适合的用途, 写 theme.py 时的取值依据
FONT_ROLES = {
    "cnb": "中文标题与强调",
    "cn": "中文正文与字幕",
    "mono": "数字读数与代码 (粗)",
    "monor": "次要标注 (细)",
}


def resolve(overrides=None):
    """
    取最终字体表: 平台缺省表加调用方给的覆盖项

    overrides 是 {字体键: 路径} 字典, 通常来自 scripts/fonts.py 的探测输出.
    覆盖项里出现表里没有的新键时照样收下, 于是用户可以自定义字体而不必改本文件.
    """
    out = default_paths()
    for k, v in (overrides or {}).items():
        out[str(k).strip()] = v
    return out


def missing_keys(paths):
    """返回 paths 里指向不存在文件的那些键, 便于启动校验报缺字体而不是报缺字形"""
    return sorted(k for k, v in paths.items() if v and not os.path.exists(v))
