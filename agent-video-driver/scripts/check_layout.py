# -*- coding: utf-8 -*-
"""
静态版面体检: 从场景模块里抽出文字绘制调用, 按真实墨迹算墨迹框, 查压字与越界

  python scripts/check_layout.py scene_module.py
  python scripts/check_layout.py scene_module.py --gap-ratio 0.15
  python scripts/check_layout.py scene_module.py --width 1080 --height 1920
  python scripts/check_layout.py scene_module.py --json temp/qa/layout.json
  python scripts/check_layout.py scene_module.py --extra-call caption
  python scripts/check_layout.py scene_module.py --safe-margin 112 --strict

为什么要有这一件: 字符图约 20px/列, 45 像素的纵向重叠在字符图上只差 2 列, 无视觉能力时
靠人眼几乎判不出来. 实测有片子出现"标题卡两行文字字高带重叠 3.5px"与"一行调试残留大字
与公式完全叠画"两处压字, 都是另写对账脚本才定位到的, 而构图核对当时显示全部正常.

判据分三档:
  硬撞  两个文本块的墨迹框 x 区间与 y 区间同时相交, 一定压字
  太挤  纵向不相交, 但间隙小于 gap_ratio x 较大那一块的字号
  未解析  位置或字号在静态上算不出来 (变量, f-string, 函数返回值), 列出来供人工核对

几何一律按**真实墨迹**算, 不按 cap 带: 中文字形占满 em 框, 墨迹高约字号的 1.0 倍,
而 cap_metrics 量的是拉丁字母 H 的字高带 (约 0.72em). 用 text_cap 做单行对齐是对的,
但拿 cap 带去反推相邻元素的纵向间距会重叠, 这也是上面第一处压字的成因.

本脚本只做静态检查: 它不执行场景模块, 也不渲染整帧. 抽不到的调用不是漏报, 是列进
未解析清单; 真正的兜底仍然是渲染后逐屏看字符图与拼图.

三条已知边界, 别把它当成完整版面验收:
  1 只抽文字绘制调用, **不抽容器**: "文字溢出卡片"与"容器内元素没居中"查不出来
  2 没有时间维度: 只在入场动画某个瞬间才出现的重叠抓不到, 静态过完还要抽帧看
  3 抽不到引擎内部画的文字 (cv.section 这类封装) 与运行时按数据拼出来的文本
要补这两类, 靠渲染后的 check_ink.py (框里有没有字) 与字符图, 不是给本脚本加开关.
"""
import argparse
import ast
import json
import os
import sys

from PIL import Image, ImageDraw, ImageFont

HERE = os.path.dirname(os.path.abspath(__file__))
if HERE not in sys.path:
    sys.path.insert(0, HERE)

# 字体路径表的唯一来源 (scripts/font_paths.py), 与 canvas.FONT_PATH 共用同一份
import font_paths as _font_paths

for _stream in (sys.stdout, sys.stderr):
    try:
        _stream.reconfigure(encoding="utf-8", errors="replace")
    except (AttributeError, ValueError):
        pass

# 字体表与 canvas.FONT_PATH 同源, 定义在 font_paths.py; 拿不到 canvas 时用这张兜底表.
# 缺省表走平台感知的 default_paths(), 跨平台不拿一组 Windows 路径
FALLBACK_FONTS = _font_paths.default_paths()

# 文字绘制调用的参数位置: 0 是位置元组, 1 是字符串, 2 是字号或目标宽度
TEXT_CALLS = {
    "text": {"size": 2},
    "text_cap": {"size": 2},
    "rich": {"parts": 1, "size": 2},
    "text_fit": {"target_w": 2},
}
# 默认留白比例: 两个中文大字块之间的纵向间隙不低于较大那一块字号的这个倍数
DEFAULT_GAP_RATIO = 0.15
DEFAULT_ANCHOR = "la"
DEFAULT_KIND = "cnb"
# 分支排他: 同一个 if 的两侧不可能同时画出来
TERMINATORS = (ast.Return, ast.Raise, ast.Continue, ast.Break)


def _is_terminating(body):
    """该语句块是不是必然中途离开 (return / raise / continue / break 收尾)"""
    if not body:
        return False
    return isinstance(body[-1], TERMINATORS)


def _stmt_lists(node):
    """该节点下的全部子语句列表 (含 try 的各 handler 体)"""
    out = []
    for field in ("body", "orelse", "finalbody"):
        v = getattr(node, field, None)
        if isinstance(v, list):
            out.append(v)
    for h in getattr(node, "handlers", None) or []:
        out.append(h.body)
    return out


def collect_scopes(tree):
    """
    给每个调用节点标上 (所属函数, 分支标签集合)

    两道过滤都靠它, 缺一条就会满屏误报:
      函数: 不同幕的函数 (s_title 与 s_chart) 从不在同一帧里出现, 不按函数分组会把
            整份场景模块里所有文字两两比一遍, 报出几十对根本没同时出现过的"压字"
      分支: 一幕多屏靠 sub(t) 分支, 同一个 if 的两侧互斥; 更常见的写法是
            `if sub(t) == 1: ...; return` 后面接默认屏, 于是"if 之后的同级语句"
            等价于 orelse, 也是互斥的一侧
    """
    scopes = {}

    def visit_exprs(node, cur, func):
        for child in ast.iter_child_nodes(node):
            if isinstance(child, ast.stmt):
                continue  # 语句交给 walk_stmt, 否则嵌套分支里的调用会丢掉标签
            if isinstance(child, ast.Call):
                scopes.setdefault(id(child), (func, cur))
            visit_exprs(child, cur, func)

    def walk_stmts(stmts, cur, func, gid=None):
        # pending 累积前面所有 return 收尾守卫的 after 标签: 链式 `if sub==0: ...; return`
        # 接 `if sub==1: ...; return` 时, 兜底语句是每一条守卫的 after 侧, 只挂第一条
        # 会让后两条守卫的分支漏判互斥, 跨屏元素被当成同屏硬撞
        pending = set()
        i = 0
        while i < len(stmts):
            st = stmts[i]
            if isinstance(st, ast.If):
                nid = id(st)
                g = gid or nid
                term = _is_terminating(st.body)
                base = cur | pending
                for s2 in st.body:
                    walk_stmt(s2, base | {("in", nid), ("inchain", g)}, func)
                for s2 in st.orelse:
                    walk_stmt(s2, base | {("else", nid), ("elsechain", g)}, func, g)
                if term:
                    pending.add(("after", nid))
            else:
                walk_stmt(st, cur | pending, func)
            i += 1

    def walk_stmt(st, cur, func, gid=None):
        inner = func
        if isinstance(st, (ast.FunctionDef, ast.AsyncFunctionDef)):
            inner = st.name
        visit_exprs(st, cur, inner)
        if isinstance(st, ast.If):
            # 嵌套 If 自己的 body/orelse 也要挂本层 nid 标签, 否则 elif 链内层
            # 分支的标签会丢, 非相邻分支配对时匹配不上
            nid = id(st)
            g = gid or nid
            for s2 in st.body:
                walk_stmt(s2, cur | {("in", nid), ("inchain", g)}, inner)
            for s2 in st.orelse:
                walk_stmt(s2, cur | {("else", nid), ("elsechain", g)}, inner, g)
            return
        for lst in _stmt_lists(st):
            walk_stmts(lst, cur, inner)

    walk_stmts(getattr(tree, "body", []), frozenset(), "<module>")
    return scopes


def exclusive(tags_a, tags_b):
    """两个标签集合是不是互斥的 (同一个 if 的两侧, 或同一条 elif 链的两侧)"""
    a_in = {g for s, g in tags_a if s in ("in", "inchain")}
    a_else = {g for s, g in tags_a if s in ("else", "elsechain")}
    b_in = {g for s, g in tags_b if s in ("in", "inchain")}
    b_else = {g for s, g in tags_b if s in ("else", "elsechain")}
    if a_in & b_else or a_else & b_in:
        return True
    for side_a, x in tags_a:
        for side_b, y in tags_b:
            if x != y:
                continue
            pair = {side_a, side_b}
            if pair == {"in", "else"} or pair == {"in", "after"}:
                return True
    return False


def load_canvas():
    """能 import canvas 就借它的字体表与画幅默认值, 拿不到就退回内置表"""
    try:
        import canvas as cv
        return cv
    except Exception:
        return None


def module_constants(path):
    """
    读模块级常量赋值, 返回 (标量层, 字典层)

    标量层: 名字 -> 取值节点列表, 按出现顺序追加; 链式覆盖时后赋值优先, 后值算
    不出来再退回前值 (场景模块常见 `W = tval("W", W)` 这种包了一层调用, 静态
    求值拿不到调用结果, 不能把前面的字面量覆盖成不可解节点).
    字典层: 名字 -> Dict 节点, 供 `SCREEN_TEXT[1][0]` 这类下标静态求值.
    返回节点而不是数值: `SIZE_BIG = 120.0` 与 `SIZE_SUB = SIZE_BIG * 0.35`
    这种链式定义只收字面量会漏掉一半, 交给 Resolver 递归求值才收得全
    """
    scalars, dicts = {}, {}
    if not path or not os.path.exists(path):
        return scalars, dicts
    try:
        with open(path, "r", encoding="utf-8") as f:
            tree = ast.parse(f.read(), filename=path)
    except (OSError, SyntaxError):
        return scalars, dicts
    for node in tree.body:
        targets, value = [], None
        if isinstance(node, ast.Assign) and len(node.targets) == 1:
            tgt = node.targets[0]
            if isinstance(tgt, ast.Name):
                targets = [tgt]
            elif isinstance(tgt, ast.Tuple):
                targets = [e for e in tgt.elts if isinstance(e, ast.Name)]
            value = node.value
            # 元组解包 `W, H = 1080, 1920`: 右侧逐分量绑回左边名字
            if isinstance(value, ast.Tuple):
                for name, elt in zip(targets, value.elts):
                    scalars.setdefault(name.id, []).append(elt)
                continue
        elif isinstance(node, ast.AnnAssign) and isinstance(node.target, ast.Name):
            targets = [node.target]
            value = node.value
        for tgt in targets:
            if isinstance(value, ast.Dict):
                dicts[tgt.id] = value
            else:
                scalars.setdefault(tgt.id, []).append(value)
    return scalars, dicts


def _bind_local(tgt, value, out):
    """单个赋值目标绑进局部表: 支持 Name 与元组解包"""
    if isinstance(tgt, ast.Name):
        out.setdefault(tgt.id, []).append(value)
    elif isinstance(tgt, ast.Tuple):
        elts = value.elts if isinstance(value, ast.Tuple) else []
        for name, elt in zip(tgt.elts, elts):
            if isinstance(name, ast.Name):
                out.setdefault(name.id, []).append(elt)


def collect_locals(func_node):
    """函数体内的局部赋值表: 名字 -> 取值节点列表 (按出现顺序), 不含嵌套函数与形参"""
    out = {}

    def walk(stmts):
        for st in stmts:
            if isinstance(st, (ast.FunctionDef, ast.AsyncFunctionDef)):
                continue
            if isinstance(st, ast.Assign):
                for tgt in st.targets:
                    _bind_local(tgt, st.value, out)
            elif isinstance(st, ast.AnnAssign) and isinstance(st.target, ast.Name):
                _bind_local(st.target, st.value, out)
            for lst in _stmt_lists(st):
                walk(lst)

    walk(func_node.body)
    return out


class Resolver:
    """
    把 ast 表达式解析成数值 / 字符串 / 容器

    查名字的顺序是: 命令行覆盖, 场景模块自己的常量, theme.py 常量, 最后 canvas 全局量.
    场景模块优先于 theme.py: 工程里允许在场景模块顶部覆盖某个主题常量
    """

    def __init__(self, layers, dict_layers, cv, overrides=None, locals_=None):
        self.layers = layers
        self.dict_layers = dict_layers
        self.cv = cv
        self.overrides = overrides or {}
        self.locals = locals_ or {}
        self.current_func = None
        self.depth = 0

    def local_value(self, key):
        """当前函数体内的局部赋值回溯; 算不出来返回 None, 交回常量层继续找"""
        if not self.current_func or self.depth > 8:
            return None
        self.depth += 1
        try:
            for node in reversed(self.locals.get(self.current_func, {}).get(key, [])):
                v = self.value(node)
                if v is not None:
                    return v
        finally:
            self.depth -= 1
        return None

    def local_node(self, key):
        """取局部绑定的原始节点 (供 fit_size 这类需要按调用形式反解的场景)"""
        if not self.current_func:
            return None
        nodes = self.locals.get(self.current_func, {}).get(key, [])
        return nodes[-1] if nodes else None

    def value(self, node):
        if node is None:
            return None
        if isinstance(node, ast.Constant):
            if isinstance(node.value, bool):
                return None
            return node.value
        if isinstance(node, ast.Name):
            return self.name(node.id)
        if isinstance(node, ast.Attribute):
            # cv.W / cv.H / cv.OX 这类画幅量: 先按场景/theme 常量取, 取不到再回落 canvas
            v = self.name(node.attr)
            if v is not None:
                return v
            if self.cv is not None:
                v = getattr(self.cv, node.attr, None)
                if isinstance(v, (int, float)) and not isinstance(v, bool):
                    return float(v)
            return None
        if isinstance(node, ast.UnaryOp) and isinstance(node.op, (ast.USub, ast.UAdd)):
            v = self.value(node.operand)
            if v is None:
                return None
            return -v if isinstance(node.op, ast.USub) else v
        if isinstance(node, ast.BinOp):
            a = self.value(node.left)
            b = self.value(node.right)
            if a is None or b is None:
                return None
            if not isinstance(a, (int, float)) or not isinstance(b, (int, float)):
                return None
            if isinstance(node.op, ast.Add):
                return a + b
            if isinstance(node.op, ast.Sub):
                return a - b
            if isinstance(node.op, ast.Mult):
                return a * b
            if isinstance(node.op, ast.Div):
                return None if b == 0 else a / b
        if isinstance(node, ast.Tuple):
            return tuple(self.value(e) for e in node.elts)
        if isinstance(node, ast.List):
            return [self.value(e) for e in node.elts]
        if isinstance(node, ast.Dict):
            out = {}
            for k, e in zip(node.keys, node.values):
                kv = self.value(k)
                if kv is not None:
                    out[kv] = self.value(e)
            return out
        if isinstance(node, ast.Subscript):
            return self.subscript(node)
        return None

    def subscript(self, node):
        """下标静态求值: 支持字典/元组/列表常量, 下标为整数字面量或可解析名字"""
        idx = self.value(node.slice)
        if idx is None:
            return None
        base = self.value(node.value)
        if isinstance(base, (ast.Dict, ast.List, ast.Tuple)):
            base = self.value(base)
        if isinstance(base, dict):
            key = int(idx) if isinstance(idx, float) else idx
            return base.get(key)
        if isinstance(base, (list, tuple)):
            i = int(idx)
            return base[i] if 0 <= i < len(base) else None
        return None

    def project_value(self, key):
        """只在场景模块/theme 常量与命令行覆盖里查, 不回落 canvas 全局量"""
        if key in self.overrides:
            return float(self.overrides[key])
        if self.depth > 8:
            return None
        for src in self.layers:
            if key in src:
                self.depth += 1
                try:
                    for node in reversed(src[key]):
                        v = self.value(node)
                        if v is not None:
                            return v
                finally:
                    self.depth -= 1
        return None

    def name(self, key):
        v = self.local_value(key)
        if v is not None:
            return v
        v = self.project_value(key)
        if v is not None:
            return v
        for dlayer in self.dict_layers:
            if key in dlayer:
                return self.value(dlayer[key])
        if self.cv is not None:
            v = getattr(self.cv, key, None)
            if isinstance(v, (int, float)) and not isinstance(v, bool):
                return float(v)
        return None


def kwarg(call, name):
    for k in call.keywords:
        if k.arg == name:
            return k.value
    return None


def source_line(src_lines, node):
    try:
        return src_lines[node.lineno - 1].strip()
    except (IndexError, AttributeError):
        return ""


def ink_rect(s, x, y, size, kind, anchor, fonts, ss=2):
    """
    把一段文字渲染到局部小图里, 量出它相对锚点 (x, y) 的真实墨迹矩形

    不按公式推 anchor: 纵向有 a/t/m/s/b/d 六种, 横向有三种, 每种差小半个字身;
    直接让 Pillow 在局部图上按同一个 anchor 画一次, 再把墨迹框减回锚点, 结果就是精确的.
    局部图只在锚点附近, 与文字在画幅上的绝对位置无关, 所以开销很小.
    """
    path = fonts.get(kind)
    if not path or not os.path.exists(path):
        return None, "字体键 %s 没有可用字体文件" % kind
    px = max(6, int(round(size * ss)))
    font = ImageFont.truetype(path, px)
    probe = ImageDraw.Draw(Image.new("L", (8, 8)))
    adv = int(probe.textlength(s, font=font)) + px
    # 局部图必须留够锚点两侧的余量: 锚点取 m 或 r 时, 墨迹会落在锚点左侧半个到一个行宽处,
    # 只按字号留边会让左边界截断墨迹, 量出来的框就偏了
    mx = adv + 16
    my = px * 2 + 24
    img = Image.new("L", (2 * mx + adv + 16, 4 * my), 0)
    ImageDraw.Draw(img).text((mx, my), s, font=font, fill=255, anchor=anchor)
    box = img.getbbox()
    if box is None:
        return None, "按该字体渲染不出墨迹 (空串或全为空白)"
    if box[0] <= 0 or box[1] <= 0 or box[2] >= img.width or box[3] >= img.height:
        return None, "墨迹顶到局部图边界, 字号或锚点异常"
    x0 = (box[0] - mx) / float(ss)
    y0 = (box[1] - my) / float(ss)
    x1 = (box[2] - mx) / float(ss)
    y1 = (box[3] - my) / float(ss)
    return {"left": x + x0, "top": y + y0, "right": x + x1, "bottom": y + y1}, ""


def fit_size(s, target_w, kind, fonts, track=0.0, ss=2, lo=12.0, hi=240.0, iters=24):
    """复刻 canvas.fit_size 的二分反解, 让 text_fit 的字号也能静态算出来

    字距 track 是字号的倍数, canvas._char_layout 里按每个字符加 track*size*SS,
    反解宽度时不能漏掉这一项, 否则带正字距的文本会被算窄, 字号反解偏大
    """
    path = fonts.get(kind)
    if not path or not os.path.exists(path):
        return None

    def width(sz):
        f = ImageFont.truetype(path, max(6, int(round(sz))))
        base = ImageDraw.Draw(Image.new("L", (8, 8))).textlength(s, font=f)
        return base + track * sz * ss * len(s)

    if width(hi) <= target_w:
        return hi
    a, b = lo, hi
    for _ in range(iters):
        mid = (a + b) / 2.0
        if width(mid) < target_w:
            a = mid
        else:
            b = mid
    return (a + b) / 2.0


def cap_baseline(kind, size, cy, cap, fonts):
    """复刻 canvas.baseline_for_cap_centre / _top: 由字高带反推基线 y"""
    path = fonts.get(kind)
    if not path or not os.path.exists(path):
        return None
    f = ImageFont.truetype(path, max(6, int(round(size))))
    ascent = f.getmetrics()[0]
    _x0, y0, _x1, y1 = f.getbbox("H")
    top, bot = float(y0 - ascent), float(y1 - ascent)
    if cap == "top":
        return cy - top
    return cy - (top + bot) / 2.0


def resolve_fit_size(node, resolver, fonts, ss):
    """反解 cv.fit_size(text, target_w, kind=...) 调用得到字号; 不是该形式返回 None"""
    if not (isinstance(node, ast.Call) and isinstance(node.func, ast.Attribute)
            and node.func.attr == "fit_size"):
        return None
    if not node.args:
        return None
    text = resolver.value(node.args[0])
    if not isinstance(text, str):
        return None
    tw = resolver.value(node.args[1]) if len(node.args) >= 2 else None
    if tw is None:
        kw = kwarg(node, "target_w") or kwarg(node, "w")
        tw = resolver.value(kw) if kw is not None else None
    if tw is None:
        return None
    kind = DEFAULT_KIND
    kn = kwarg(node, "kind")
    if kn is not None:
        kv = resolver.value(kn)
        if isinstance(kv, str):
            kind = kv
    track = resolver.value(kwarg(node, "track")) or 0.0
    hi = resolver.value(kwarg(node, "hi"))
    kwargs = {"hi": float(hi)} if hi is not None else {}
    return fit_size(text, tw, kind, fonts, track, ss, **kwargs)


def collect_blocks(path, resolver, fonts, extra_calls, ss):
    """扫出全部文字绘制调用, 返回 (已解析块, 未解析清单)"""
    with open(path, "r", encoding="utf-8") as f:
        text = f.read()
    tree = ast.parse(text, filename=path)
    src_lines = text.splitlines()
    scopes = collect_scopes(tree)
    locals_map = {}
    for node in tree.body:
        if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)):
            locals_map[node.name] = collect_locals(node)
    resolver.locals = locals_map
    names = dict(TEXT_CALLS)
    for extra in extra_calls:
        names[extra] = {"size": 2}

    blocks = []
    unresolved = []

    # 疑似画字封装: 属性调用 + 实参含字符串字面量, 但方法名不在已登记集合里.
    # 这类调用一律进 unresolved, 绝不能静默丢掉 (见下面那段注释).
    # 量字但不画字的调用: 吃字符串与数值, 却不在画面上留任何东西.
    # 把它们混进未解析只会让那份列表变噪声, 真正漏检反而被淹掉.
    MEASURE_ONLY = ("fit_size", "measure", "text_runs", "cap_metrics",
                    "measure_text", "text_width")

    def looks_like_draw(node):
        """
        判据是"实参里有像文案的字符串 **且** 有数值", 两条都要满足:

        - 只有字符串不够: `cv.configure(..., frames="temp/frames_x")` 这类调用也带字符串,
          但它画不出字, 算进去会让未解析列表变噪声, 反而淹掉真的漏检
        - 加数值这一条是因为画字调用必有坐标或字号, 路径类调用没有
        再叠一条"字符串不像路径": 含盘符或分隔符的一律不算屏幕文字
        """
        # 只看位置参数里的字符串: 画字调法的文案几乎总是位置参数
        # (c.text((x, y), "字", size, color)), 而引擎级调用把说明性字符串放在
        # keyword 上 (configure(frames="temp/..."), ensure_bg(top=(9,17,35))).
        # 这一刀让 configure 与 ensure_bg 不再被误判成画字封装.
        has_text = False
        has_num = False
        for a in list(node.args):
            for sub in ast.walk(a):
                if isinstance(sub, ast.Constant):
                    v = sub.value
                    if isinstance(v, str) and v.strip() and "/" not in v \
                            and "\\" not in v and ":" not in v:
                        has_text = True
                    elif isinstance(v, (int, float)) and not isinstance(v, bool):
                        has_num = True
        return has_text and has_num

    def likely_draw_names(node):
        """取被调用者与它的根对象名, 例如 c.my_text -> ("my_text", "c")"""
        fn = node.func
        root = None
        if isinstance(fn, ast.Attribute) and isinstance(fn.value, ast.Name):
            root = fn.value.id
        return fn.attr, root

    for node in ast.walk(tree):
        if not isinstance(node, ast.Call):
            continue
        fn = node.func
        if not isinstance(fn, ast.Attribute):
            continue
        if fn.attr not in names:
            # 不是已登记的画字调用, 但长得像 (有字符串实参): 记进未解析并提示.
            # 只在根对象像画布时才提示 (c / cv / self), 免得把业务方法的
            # 字符串参数也当成漏检, 那会让未解析列表变成噪声.
            nm, root = likely_draw_names(node)
            if nm in MEASURE_ONLY:
                continue
            if root in ("c", "cv", "self", "canvas") and looks_like_draw(node):
                unresolved.append({
                    "line": node.lineno, "call": nm,
                    "why": "疑似画字封装但不在 TEXT_CALLS 里, 已跳过几何计算",
                    "source": source_line(src_lines, node),
                })
            continue
        spec = names[fn.attr]
        line = node.lineno
        snippet = source_line(src_lines, node)
        scope = scopes.get(id(node), ("<module>", ()))
        resolver.current_func = scope[0]

        def push(b):
            b["func"] = scope[0]
            b["tags"] = scope[1]
            blocks.append(b)

        def bail(why, s_hint=""):
            unresolved.append({"line": line, "call": fn.attr, "why": why,
                               "text": s_hint, "source": snippet})

        def resolve_size(size_node):
            """字号回溯: 常量/算术 -> fit_size 调用 -> 局部绑定的 fit_size 调用"""
            if size_node is None:
                return None
            v = resolver.value(size_node)
            if v is not None:
                return v
            v = resolve_fit_size(size_node, resolver, fonts, ss)
            if v is not None:
                return v
            if isinstance(size_node, ast.Name):
                bound = resolver.local_node(size_node.id)
                if bound is not None:
                    return resolve_fit_size(bound, resolver, fonts, ss)
            return None

        pos = node.args[0] if len(node.args) >= 1 else (
            kwarg(node, "xy") or kwarg(node, "pos") or kwarg(node, "p"))
        if pos is None:
            bail("位置是关键字参数但没有 xy/pos 实参")
            continue
        # 别名链: p = (X, Y) 这种先把名字解析成元组, 再取两个分量
        if isinstance(pos, ast.Name):
            resolved = resolver.value(pos)
            if isinstance(resolved, tuple):
                pos = ast.Tuple(elts=[ast.Constant(resolved[0]),
                                      ast.Constant(resolved[1])], ctx=ast.Load())
        if not (isinstance(pos, ast.Tuple) and len(pos.elts) == 2):
            bail("位置不是二元元组字面量")
            continue
        x = resolver.value(pos.elts[0])
        y = resolver.value(pos.elts[1])
        if x is None or y is None:
            bail("位置的 x 或 y 算不出数值")
            continue

        kind_node = kwarg(node, "kind")
        kind = resolver.value(kind_node) if kind_node is not None else None
        if not isinstance(kind, str):
            kind = DEFAULT_KIND

        if "parts" in spec:
            parts = node.args[1] if len(node.args) >= 2 else kwarg(node, "parts")
            if not isinstance(parts, (ast.List, ast.Tuple)):
                bail("rich 的 parts 不是列表字面量")
                continue
            size_node = kwarg(node, "size") or (
                node.args[spec["size"]] if len(node.args) > spec["size"] else None)
            size = resolve_size(size_node)
            if size is None:
                bail("rich 的字号算不出数值")
                continue
            cur = x
            for el in parts.elts:
                if not (isinstance(el, ast.Tuple) and len(el.elts) == 3):
                    bail("rich 的 parts 元素不是三元元组")
                    break
                s_el = el.elts[0]
                if not isinstance(s_el, ast.Constant) or not isinstance(s_el.value, str):
                    bail("rich 的 parts 里有非字面量文本")
                    break
                k_el = el.elts[1]
                kk = k_el.value if isinstance(k_el, ast.Constant) else kind
                rect, why = ink_rect(s_el.value, cur, y, size, kk, "ls", fonts, ss)
                if rect is None:
                    bail("rich 片段量不出墨迹: %s" % why, s_el.value)
                    break
                push({"line": line, "call": "rich", "text": s_el.value,
                      "kind": kk, "size": size, "anchor": "ls",
                      "rect": rect, "source": snippet})
                cur = rect["right"]
            continue

        s_node = node.args[1] if len(node.args) >= 2 else (
            kwarg(node, "text") or kwarg(node, "s") or kwarg(node, "label"))
        if s_node is None:
            bail("文本是关键字参数但没有 text/s 实参")
            continue
        s = None
        if isinstance(s_node, ast.Constant) and isinstance(s_node.value, str):
            s = s_node.value
        else:
            resolved = resolver.value(s_node)
            if isinstance(resolved, str):
                s = resolved
        if s is None:
            bail("文本不是字符串字面量, 也解析不到字典/常量下标 (拼接或变量)")
            continue
        if not s.strip():
            continue

        track_node = kwarg(node, "track")
        track = resolver.value(track_node) if track_node is not None else 0.0
        track = track or 0.0

        if "target_w" in spec:
            tw_node = kwarg(node, "target_w") or (
                node.args[spec["target_w"]] if len(node.args) > spec["target_w"] else None)
            tw = resolver.value(tw_node) if tw_node is not None else None
            if tw is None:
                bail("text_fit 的目标宽度算不出数值", s)
                continue
            size = fit_size(s, tw, kind, fonts, track, ss)
            if size is None:
                bail("text_fit 的字号反解失败 (字体缺失)", s)
                continue
            anchor_node = kwarg(node, "anchor")
            anchor = anchor_node.value if isinstance(anchor_node, ast.Constant) else DEFAULT_ANCHOR
            rect, why = ink_rect(s, x, y, size, kind, anchor, fonts, ss)
            if rect is None:
                bail("量不出墨迹: %s" % why, s)
                continue
            push({"line": line, "call": "text_fit", "text": s, "kind": kind,
                  "size": size, "anchor": anchor, "rect": rect, "source": snippet})
            continue

        size_node = kwarg(node, "size") or (
            node.args[spec["size"]] if len(node.args) > spec["size"] else None)
        size = resolve_size(size_node)
        if size is None:
            bail("字号算不出数值", s)
            continue

        if fn.attr == "text_cap":
            cap_node = kwarg(node, "cap")
            cap = cap_node.value if isinstance(cap_node, ast.Constant) else "center"
            hal_node = kwarg(node, "halign")
            halign = hal_node.value if isinstance(hal_node, ast.Constant) else "l"
            if cap not in ("center", "top") or halign not in ("l", "m", "r"):
                bail("cap 或 halign 取值不认识", s)
                continue
            by = cap_baseline(kind, size, y, cap, fonts)
            if by is None:
                bail("字高带反推基线失败 (字体缺失)", s)
                continue
            anchor = halign + "s"
            rect, why = ink_rect(s, x, by, size, kind, anchor, fonts, ss)
            if rect is None:
                bail("量不出墨迹: %s" % why, s)
                continue
            push({"line": line, "call": "text_cap", "text": s, "kind": kind,
                  "size": size, "anchor": anchor, "rect": rect,
                  "cap": cap, "source": snippet})
            continue

        anchor_node = kwarg(node, "anchor")
        anchor = anchor_node.value if isinstance(anchor_node, ast.Constant) else DEFAULT_ANCHOR
        if not isinstance(anchor, str) or len(anchor) < 2:
            bail("anchor 取值不认识", s)
            continue
        rect, why = ink_rect(s, x, y, size, kind, anchor, fonts, ss)
        if rect is None:
            bail("量不出墨迹: %s" % why, s)
            continue
        push({"line": line, "call": fn.attr, "text": s, "kind": kind,
              "size": size, "anchor": anchor, "rect": rect, "source": snippet})

    return blocks, unresolved


def jsonable(value):
    """
    把块里的集合类型转成 JSON 能写的形态

    tags 是 frozenset, 直接进 json.dump 会抛 Object of type frozenset is not JSON
    serializable, 于是 --json 落不出文件, 而下游的 check_ink.py 正靠这份 JSON 拿框的
    位置. 排序后再转列表, 保证同一份源码每次落出的 JSON 字节一致
    """
    if isinstance(value, (set, frozenset)):
        return sorted(str(x) for x in value)
    if isinstance(value, dict):
        return {k: jsonable(v) for k, v in value.items()}
    if isinstance(value, (list, tuple)):
        return [jsonable(v) for v in value]
    return value


def overlaps(a, b):
    return (a["left"] < b["right"] and b["left"] < a["right"]
            and a["top"] < b["bottom"] and b["top"] < a["bottom"])


def analyse(blocks, gap_ratio):
    """
    两两比较, 分三类收

    只在同一函数内比: 不同幕的函数不会同时出现在一帧里, 跨函数比全是误报
    同函数内再按分支排他过滤: 同一个 if 的两侧互斥, 分别归进 branch 清单只做提示
    """
    hits = []
    tight = []
    branch = []
    order = sorted(blocks, key=lambda b: b["rect"]["top"])
    for i in range(len(order)):
        for j in range(i + 1, len(order)):
            a, b = order[i], order[j]
            if a["func"] != b["func"]:
                continue
            ra, rb = a["rect"], b["rect"]
            x_hit = ra["left"] < rb["right"] and rb["left"] < ra["right"]
            if not x_hit:
                continue
            excl = exclusive(a["tags"], b["tags"])
            if overlaps(ra, rb):
                ox = min(ra["right"], rb["right"]) - max(ra["left"], rb["left"])
                oy = min(ra["bottom"], rb["bottom"]) - max(ra["top"], rb["top"])
                item = {"a": a, "b": b, "overlap_x": ox, "overlap_y": oy}
                (branch if excl else hits).append(item)
                continue
            if excl:
                continue
            gap = rb["top"] - ra["bottom"]
            if gap < 0:
                continue
            need = gap_ratio * max(a["size"], b["size"])
            if need > 0 and gap < need:
                tight.append({"a": a, "b": b, "gap": gap, "need": need})
    return hits, tight, branch


def out_of_bounds(blocks, w, h, margin, bottom_margin):
    """
    逐块检查墨迹框是否超出安全边距

    越界与压字是两类不同的问题: 压字是块与块互相压, 越界是块自己贴到了画面边上.
    贴边的文字在平台 UI (进度条, 标题栏, 竖屏的上下安全区) 上会被遮掉一部分, 而
    逐屏亮度与字符图都看不出来

    bottom_margin 单独放宽: 底部字幕带与底部进度线是版面家具, 它们的 y 由
    canvas.caption_y() 与 canvas.footer_y() 定, 本来就贴着下沿, 按左右上三边的
    边距去卡会满屏误报
    """
    bad = []
    for b in blocks:
        r = b["rect"]
        over = []
        if r["left"] < margin:
            over.append("左越界 %d px" % int(margin - r["left"]))
        if r["top"] < margin:
            over.append("上越界 %d px" % int(margin - r["top"]))
        if r["right"] > w - margin:
            over.append("右越界 %d px" % int(r["right"] - (w - margin)))
        if r["bottom"] > h - bottom_margin:
            over.append("下越界 %d px" % int(r["bottom"] - (h - bottom_margin)))
        if over:
            bad.append({"block": b, "over": over})
    return bad


def preview(s, n=18):
    s = s.replace("\n", " ")
    return s if len(s) <= n else s[:n] + "..."


def print_report(blocks, unresolved, hits, tight, branch, gap_ratio, oob=(), safe=(0, 0, 0)):
    print("=" * 84)
    print("版面静态体检: 文字绘制调用 %d 处, 涉及 %d 个函数"
          % (len(blocks), len(set(b["func"] for b in blocks))))
    print("=" * 84)
    print("")
    print("%-5s %-14s %-9s %-18s %-6s %7s %-4s %17s" %
          ("行", "函数", "调用", "文本", "字体", "字号", "锚点", "y 区间"))
    for b in sorted(blocks, key=lambda x: (x["func"], x["rect"]["top"], x["line"])):
        r = b["rect"]
        print("%-5d %-14s %-9s %-18s %-6s %7.1f %-4s %7.1f 到 %-7.1f" %
              (b["line"], b["func"][:14], b["call"], preview(b["text"]), b["kind"],
               b["size"], b["anchor"], r["top"], r["bottom"]))

    print("")
    if hits:
        print("[硬撞] %d 对文本块的墨迹框相交, 一定压字:" % len(hits))
        for h in hits:
            print("  行 %d \"%s\" 与 行 %d \"%s\" (都在 %s 里)"
                  % (h["a"]["line"], preview(h["a"]["text"]),
                     h["b"]["line"], preview(h["b"]["text"]), h["a"]["func"]))
            print("      x 方向重叠 %.1f px, y 方向重叠 %.1f px"
                  % (h["overlap_x"], h["overlap_y"]))
            print("      %s" % h["a"]["source"])
            print("      %s" % h["b"]["source"])
    else:
        print("[硬撞] 无: 同一函数内没有文本块的墨迹框相交")

    print("")
    if oob:
        print("[越界] %d 个文本块的墨迹框超出安全边距, 会被平台 UI 遮掉一部分:" % len(oob))
        for o in oob:
            b = o["block"]
            r = b["rect"]
            print("  行 %d \"%s\" (%s): %s"
                  % (b["line"], preview(b["text"]), b["func"], ", ".join(o["over"])))
            print("      墨迹框 x %.1f 到 %.1f, y %.1f 到 %.1f; %s"
                  % (r["left"], r["right"], r["top"], r["bottom"], b["source"]))
    else:
        print("[越界] 无: 全部文本块的墨迹框都在安全边距内")

    print("")
    if tight:
        print("[太挤] %d 对文本块的纵向间隙小于 %.2f x 较大字号:" % (len(tight), gap_ratio))
        for t in tight:
            print("  行 %d \"%s\" 与 行 %d \"%s\" (%s): 间隙 %.1f px, 建议不低于 %.1f px"
                  % (t["a"]["line"], preview(t["a"]["text"]),
                     t["b"]["line"], preview(t["b"]["text"]), t["a"]["func"],
                     t["gap"], t["need"]))
    else:
        print("[太挤] 无: 同一函数内的纵向间隙都够")

    if branch:
        print("")
        print("[分支内撞] %d 对落在互斥分支里, 只做提示不作为不合格:" % len(branch))
        for h in branch:
            print("  行 %d \"%s\" 与 行 %d \"%s\" (%s): y 方向重叠 %.1f px, 请确认两条分支"
                  "确实不会同时走到"
                  % (h["a"]["line"], preview(h["a"]["text"]),
                     h["b"]["line"], preview(h["b"]["text"]), h["a"]["func"],
                     h["overlap_y"]))

    if unresolved:
        print("")
        print("[未解析] %d 处调用算不出几何, 需要人工核对:" % len(unresolved))
        print("      其中标了 \"疑似画字封装\" 的, 若它确实会画字, 把它加进 TEXT_CALLS")
        print("      或用 --extra-call 声明一次, 否则版面检查会整体跳过这个封装")
        for u in unresolved[:40]:
            print("  行 %d %s: %s" % (u["line"], u["call"], u["why"]))
            snippet = u.get("source") or u.get("snippet")
            if snippet:
                print("      %s" % snippet)
        if len(unresolved) > 40:
            print("  ... 另有 %d 处" % (len(unresolved) - 40))

    print("")
    print("说明: 几何按真实墨迹算 (中文字形墨迹约为字号的 1.0 倍, 而 cap 带只有约 0.72 倍);")
    print("      只在同一函数内两两比较, 互斥分支只提示; 引擎内部画的文字 (cv.section 这类")
    print("      封装) 抽不到, 运行时按数据拼出来的文本也抽不到, 这些仍要靠字符图与拼图兜底")


def main(argv=None):
    ap = argparse.ArgumentParser(
        description="静态版面体检: 检查场景模块里的文字块是否互相压字")
    ap.add_argument("scene", help="场景模块路径, 例如 scene_module.py")
    ap.add_argument("--theme", default=None,
                    help="theme.py 路径, 缺省取场景模块同目录下的 theme.py")
    ap.add_argument("--width", type=float, default=None, help="画幅宽, 覆盖 theme 与 canvas")
    ap.add_argument("--height", type=float, default=None, help="画幅高, 覆盖 theme 与 canvas")
    ap.add_argument("--gap-ratio", type=float, default=DEFAULT_GAP_RATIO,
                    help="纵向最小留白, 单位是较大那一块的字号 (缺省 %.2f)" % DEFAULT_GAP_RATIO)
    ap.add_argument("--extra-call", action="append", default=[], metavar="NAME",
                    help="额外当作文字绘制调用的方法名 (与 text 同签名), 可重复")
    ap.add_argument("--safe-margin", type=float, default=None, metavar="PX",
                    help="安全边距像素; 不给时按画幅短边的 10.4%% 折算 (与 canvas.margin_px() 同口径), "
                         "给 0 表示不查越界")
    ap.add_argument("--bottom-margin", type=float, default=None, metavar="PX",
                    help="下沿安全边距像素; 不给时取安全边距与画幅短边 180/1080 的较大值, "
                         "因为底部字幕带本来就贴着下沿, 按左右上三边去卡会满屏误报")
    ap.add_argument("--json", dest="json_path", default=None, help="把结果写成 JSON")
    ap.add_argument("--strict", action="store_true",
                    help="有未解析项或太挤项时也判不合格 (缺省只报不合格于硬撞)")
    args = ap.parse_args(argv)

    if not os.path.exists(args.scene):
        print("错误: 找不到场景模块 %s" % args.scene)
        return 2

    cv = load_canvas()
    fonts = dict(getattr(cv, "FONT_PATH", FALLBACK_FONTS) if cv else FALLBACK_FONTS)
    ss = int(getattr(cv, "SS", 2) or 2)

    theme_path = args.theme or os.path.join(os.path.dirname(os.path.abspath(args.scene)),
                                            "theme.py")
    # 场景模块自己的常量优先于 theme.py: 工程里允许在场景模块顶部覆盖主题常量
    scene_scalars, scene_dicts = module_constants(args.scene)
    theme_scalars, theme_dicts = module_constants(theme_path)
    overrides = {}
    if args.width is not None:
        overrides["W"] = args.width
    if args.height is not None:
        overrides["H"] = args.height

    resolver = Resolver([scene_scalars, theme_scalars], [scene_dicts, theme_dicts],
                        cv, overrides)
    blocks, unresolved = collect_blocks(args.scene, resolver, fonts,
                                        args.extra_call, ss)
    hits, tight, branch = analyse(blocks, args.gap_ratio)

    # 画幅取 theme 与覆盖之后的实际值, 越界判据要用它算安全边距.
    # 常量是表达式节点 (module_constants 故意只收节点), 所以走 Resolver.value 求值,
    # 直接读 dict 拿到的是 ast 节点而不是数字
    w_proj = resolver.project_value("W")
    h_proj = resolver.project_value("H")
    w = resolver.value(ast.Name(id="W", ctx=ast.Load()))
    h = resolver.value(ast.Name(id="H", ctx=ast.Load()))
    if w is None:
        w = float(getattr(cv, "W", 1920) or 1920)
    if h is None:
        h = float(getattr(cv, "H", 1080) or 1080)
    # 场景模块/theme 都没给出 W/H 时, 回落的 canvas 默认画幅不是工程真实画幅,
    # 越界判据不可信; 不能把这种结果当成"通过"的版面体检
    canvas_unreliable = w_proj is None or h_proj is None
    if canvas_unreliable:
        print("[警告] 画幅常量 W/H 未在场景模块或 theme.py 解析到, 越界判据按 "
              "默认 %.0fx%.0f 估算, 不可信; 可用 --width/--height 显式指定" % (w, h))
    short = min(w, h)
    if args.safe_margin is not None:
        margin = float(args.safe_margin)
    else:
        margin = round(short * 112.0 / 1080.0)
    if args.bottom_margin is not None:
        bottom_margin = float(args.bottom_margin)
    else:
        bottom_margin = max(margin, round(short * 180.0 / 1080.0))
    oob = out_of_bounds(blocks, w, h, margin, bottom_margin) if margin > 0 else []

    print_report(blocks, unresolved, hits, tight, branch, args.gap_ratio,
                 oob, (margin, bottom_margin, short))

    if args.json_path:
        parent = os.path.dirname(os.path.abspath(args.json_path))
        if parent:
            os.makedirs(parent, exist_ok=True)
        # 原子写: 这个 JSON 是 check_ink.py --blocks 的唯一输入, 写一半被中断
        # 会让它读到截断 JSON 而报出看不懂的错. 与 timing.py 的 plan.json 同一口径
        _tmp = args.json_path + ".tmp"
        with open(_tmp, "w", encoding="utf-8") as f:
            json.dump({"scene": args.scene, "theme": theme_path,
                       "canvas": {"w": w, "h": h, "safe_margin": margin,
                                  "bottom_margin": bottom_margin,
                                  "unreliable": canvas_unreliable},
                       "blocks": [jsonable(b) for b in blocks], "unresolved": unresolved,
                       "collisions": [{"a": c["a"]["line"], "b": c["b"]["line"],
                                       "overlap_x": c["overlap_x"],
                                       "overlap_y": c["overlap_y"]} for c in hits],
                       "branch_collisions": [{"a": c["a"]["line"], "b": c["b"]["line"],
                                              "overlap_y": c["overlap_y"]} for c in branch],
                       "tight": [{"a": t["a"]["line"], "b": t["b"]["line"],
                                  "gap": t["gap"], "need": t["need"]} for t in tight],
                       "out_of_bounds": [{"line": o["block"]["line"], "over": o["over"]}
                                         for o in oob]},
                      f, ensure_ascii=False, indent=2)
        os.replace(_tmp, args.json_path)
        print("")
        print("wrote %s" % args.json_path)
        print("  这份 JSON 是下游的输入: check_ink.py 用它去量每个框里有没有字 "
              "(python scripts/check_ink.py <帧.png> --blocks %s)" % args.json_path)

    if hits:
        return 1
    if oob:
        return 1
    if canvas_unreliable:
        return 1
    if args.strict and (unresolved or tight):
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
