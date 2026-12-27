# -*- coding: utf-8 -*-
"""
文本字形体检: 渲染前确认字体认不认识你要写的字

  python scripts/check_text.py
  python scripts/check_text.py "坐标系 · 向量" "≈¥0.05" "iPr2Zn"
  python scripts/check_text.py --font cnb "硤 硖 卡甘"
  python scripts/check_text.py --from-plan temp/plan.json
  python scripts/check_text.py --from-source scene_module.py
  python scripts/check_text.py --from-plan temp/plan.json --from-source scene_module.py
  python scripts/check_text.py --from-source scene_module.py --with-docstring
  python scripts/check_text.py --from-source scene_module.py --drawn-only

上屏字符串的真正单一来源是 plan.json 加场景代码里的字面量, 手工整理常量表必然漂移;
--from-plan 读计划里每屏的文字, --from-source 用 ast 抽场景模块里的字符串字面量,
两种来源可以同时给, 合并去重后逐字体体检. 渲染期审计是最后一道兜底, 两者都要用.

--from-source 默认跳过 docstring: 它在 AST 里就是 Expr(Constant(str)), 不过滤时模块级与
每个函数的 docstring 都会被当成上屏文字, 实测一个场景模块因此报出 462 条"缺字形",
全部是注释性文字, 会把真实问题淹掉. 想看含 docstring 的全量字面量时加 --with-docstring.

再加 --drawn-only 可以只收"会被画到画面上"的字面量 (画字调用的实参, 以及被它们引用到的
模块级常量), 把 print 的 CLI 提示与报错文案也滤掉, 并尽量连字体键一起抽出来按键分组体检,
于是"中文文案去撞等宽字体"这类噪声也一并消失; 代价是"先存进局部变量再传给画字调用"的文本
会漏掉, 所以它不是缺省行为. 场景模块较大, 提示语很多时推荐用它.

模块级字典常量表 (形如 SCREEN_TEXT = {1: ("中文", "English")}) 也会被静态求值:
下标为整数字面量或字符串字面量时, 取出对应条目字符串一并体检; 下标是变量的条目解不出,
按盲区交给渲染期审计兜底.

项目自定义的封装 (例如 caption) 内部用什么字体静态看不出来, 默认按全部字体键体检;
用 --call-kind caption=cnb 声明一次就能把它收进对应的键, 可重复给. 封装内混用两个以上
字体键时静态拆不开, 需拆开封装或分别跑本脚本.

未标字体键的文本按字符分档: 含中文的只进 cnb/cn 两个中文字体键体检, 不撞等宽键;
其余拉丁与符号文本仍按全部字体键体检. 真缺字形退出 1, 未标字体键本身只出提示.

判定方式是位图精确比对: 把待测字符与私用区字符分别渲染成位图, 完全相同即为豆腐块
不要用字宽做判据, 上标下标这类窄字符的字宽与豆腐块接近, 会大量误报
"""
import ast
import json
import os
import sys

# 字体路径表的唯一来源 (scripts/font_paths.py), 与 canvas.FONT_PATH 共用同一份
import font_paths as _font_paths

# 本脚本会打印字体是否认识 ✓ ₂ 这类特殊字符, GBK 控制台直接 print 会抛
# UnicodeEncodeError 把体检结果变成裸 traceback, 先把输出流转成可容错的 UTF-8
try:
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
except (AttributeError, ValueError):
    pass

import numpy as np
from PIL import Image, ImageDraw

# 与 canvas.FONT_PATH 同一份定义 (font_paths.py): 字形体检必须体检渲染真正会用的字体;
# 缺省表走平台感知的 default_paths(), 跨平台不拿一组 Windows 路径
FONTS = _font_paths.default_paths()
PUA = "\ue000"
# 中文字体键与等宽字体键: 未标字体键的中文只进中文字体键, 不撞等宽键
CJK_KINDS = ("cnb", "cn")
DEFAULT_TEXTS = [
    "坐标系 · 向量", "2026 诺贝尔化学奖", "不对称有机合成中的非线性效应与自催化",
    "≈¥0.05  (≈$0.0071)", "a · b = |a||b|cos(θ)", "λ 数乘 旋转",
    "iPr2Zn  嘧啶醛  手性醇", "¹³C / ¹⁸O", "→ ← ↑ ↓ ✓ ✗", "R S meso ee",
]


def bitmap(ch, font, size=96):
    im = Image.new("L", (size, size), 0)
    ImageDraw.Draw(im).text((16, 16), ch, font=font, fill=255)
    return np.asarray(im)


def check(font_path, kind, texts):
    if not os.path.exists(font_path):
        print("[miss] 字体不存在 %s" % font_path)
        return 1
    font = ImageFont_truetype(font_path)
    tofu = bitmap(PUA, font)
    bad = []
    seen = set()
    for t in texts:
        for ch in t:
            if ch in seen or ch.isspace():
                continue
            seen.add(ch)
            if np.array_equal(bitmap(ch, font), tofu):
                bad.append(ch)
    if bad:
        print("[bad]  %-6s 缺字形 %d 个: %s" % (kind, len(bad),
              " ".join("%s(U+%04X)" % (c, ord(c)) for c in bad)))
        return 1
    print("[ok]   %-6s 共 %d 个字符全部有字形" % (kind, len(seen)))
    return 0


def ImageFont_truetype(path):
    from PIL import ImageFont
    return ImageFont.truetype(path, 64)


def texts_from_plan(path):
    """
    从 plan.json 抽每屏文字 (scenes[].screens[].text); 兼容顶层 screens
    """
    with open(path, "r", encoding="utf-8") as f:
        js = json.load(f)
    out = []
    for sc in js.get("scenes") or []:
        for s in sc.get("screens") or []:
            t = s.get("text")
            if t:
                out.append(str(t))
    if not out and isinstance(js.get("screens"), list):
        for s in js["screens"]:
            if isinstance(s, dict) and s.get("text"):
                out.append(str(s["text"]))
    return out


def font_overrides(path):
    """
    解析场景模块或 theme 里 configure(FONT_PATH={...}) 的字体键 -> 路径字面量覆盖

    体检必须用渲染期真正生效的字体表: 只查缺省表会漏掉工程在 theme 或
    场景模块顶部写的 FONT_PATH 覆盖, 出现"体检报缺字形, 渲染其实正常"的假警报.
    字典值不是字符串字面量时 (取值函数, 变量) 不收, 交给渲染期审计兜底.
    """
    out = {}
    try:
        with open(path, "r", encoding="utf-8") as f:
            tree = ast.parse(f.read(), filename=path)
    except (OSError, SyntaxError):
        return out
    for node in ast.walk(tree):
        if not isinstance(node, ast.Call):
            continue
        for kw in node.keywords:
            if kw.arg != "FONT_PATH" or not isinstance(kw.value, ast.Dict):
                continue
            for k, v in zip(kw.value.keys, kw.value.values):
                if isinstance(k, ast.Constant) and isinstance(k.value, str) \
                        and isinstance(v, ast.Constant) and isinstance(v.value, str):
                    out[k.value] = v.value
    return out


def apply_source_fonts(source_path):
    """把场景模块与其同目录 theme.py 的 FONT_PATH 覆盖并进体检字体表, 返回覆盖说明"""
    merged = {}
    theme_path = os.path.join(os.path.dirname(os.path.abspath(source_path)), "theme.py")
    for p in (theme_path, source_path):
        if os.path.exists(p):
            merged.update(font_overrides(p))
    FONTS.update(merged)
    return sorted(merged)


def _docstring_ids(tree):
    """
    收集全部 docstring 字面量节点的 id

    Python 的 docstring 在 AST 里就是一个 Expr(Constant(str)), 与上屏文本无法从类型上区分.
    不过滤时模块级与每个函数的 docstring 都会被当成"要上屏的文字", 实测一个场景模块因此
    报出 462 条"缺字形", 全部来自注释性文字, 会把真实问题淹掉
    """
    ids = set()
    for node in ast.walk(tree):
        if not isinstance(node, (ast.Module, ast.FunctionDef, ast.AsyncFunctionDef,
                                 ast.ClassDef)):
            continue
        if ast.get_docstring(node, clean=False) is None:
            continue
        body = getattr(node, "body", None) or []
        if body:
            first = body[0]
            if isinstance(first, ast.Expr) and isinstance(first.value, ast.Constant):
                ids.add(id(first.value))
    return ids


# --drawn-only 认的画字调用: 前四个是引擎方法, 其余是场景模块里常见的上屏封装
DRAW_CALLS = frozenset((
    "text", "text_fit", "text_cap", "rich", "measure", "text_runs",
    "caption", "section", "title", "subtitle", "label", "note", "hud",
    "readout", "chip", "badge", "legend", "footer", "credit",
))


def _str_literal_ids(node):
    """收集一个表达式子树里全部字符串字面量节点的 id (含 f-string 的静态部分)"""
    ids = set()
    for sub in ast.walk(node):
        if isinstance(sub, ast.Constant) and isinstance(sub.value, str):
            ids.add(id(sub))
        elif isinstance(sub, ast.JoinedStr):
            for v in sub.values:
                if isinstance(v, ast.Constant) and isinstance(v.value, str):
                    ids.add(id(v))
    return ids


def _drawn_literal_ids(tree):
    """
    只留"会被画到画面上"的字面量: 画字调用的实参, 以及模块级常量

    场景模块里还有大量非上屏字面量: `print` 的 CLI 提示, 报错文案, argparse 的 help.
    实测模板的 164 段里, 有 167 个汉字来自这些提示语, 而它们在等宽字体下必然"缺字形",
    于是真问题被淹掉. 上屏文案的两种可靠来源就是"传给画字调用"与"放在模块级常量里"
    """
    keep = set()
    for node in ast.walk(tree):
        if not isinstance(node, ast.Call):
            continue
        fn = node.func
        name = fn.attr if isinstance(fn, ast.Attribute) else (
            fn.id if isinstance(fn, ast.Name) else None)
        if name not in DRAW_CALLS:
            continue
        for a in list(node.args) + [k.value for k in node.keywords]:
            keep |= _str_literal_ids(a)
    for node in getattr(tree, "body", []):
        if isinstance(node, ast.Assign):
            keep |= _str_literal_ids(node.value)
    return keep


def _const_value(node):
    """把静态可求值的常量表达式解成 Python 值; 解不出返回 None"""
    if isinstance(node, ast.Constant):
        return node.value
    if isinstance(node, (ast.Tuple, ast.List)):
        out = []
        for e in node.elts:
            v = _const_value(e)
            if v is None:
                return None
            out.append(v)
        return tuple(out) if isinstance(node, ast.Tuple) else out
    if isinstance(node, ast.Dict):
        out = {}
        for k, v in zip(node.keys, node.values):
            if not isinstance(k, ast.Constant):
                return None
            kv = _const_value(v)
            if kv is None:
                return None
            out[k.value] = kv
        return out
    if isinstance(node, ast.Call):
        # tval("FONT_TEXT", "cnb") 这类取值函数: 兜底字面量取最后一个字符串实参
        lits = [a.value for a in node.args
                if isinstance(a, ast.Constant) and isinstance(a.value, str)]
        if lits:
            return lits[-1]
    return None


def _flat_strings(value):
    """把嵌套的元组/列表/字典常量拍平成字符串条目"""
    if isinstance(value, str):
        yield value
    elif isinstance(value, dict):
        for v in value.values():
            yield from _flat_strings(v)
    elif isinstance(value, (list, tuple)):
        for v in value:
            yield from _flat_strings(v)


def _has_cjk(text):
    return any("\u4e00" <= ch <= "\u9fff" for ch in text)


def _drawn_pairs(tree, with_docstring, call_kinds=None):
    """
    返回 [(文本, 字体键或 None), ...]

    收两类: 画字调用的实参, 以及**被画字调用引用到的**模块级常量.
    不无差别地收全部模块级常量: 那里面多数是字体键, 字号与署名配置, 不是上屏文本,
    全收进来等于把 --drawn-only 的精度又还回去了

    字体键的确定顺序是: 调用自己的 kind 关键字 > call_kinds 里为该调用名声明的键 > 未知.
    同一个常量被多个不同字体键的调用引用时, 静态上分不出归属, 标成未知, 交给中文字体键
    与全部字体键的分档体检; 嫌吵就用 --call-kind 或在调用处写死 kind 关键字.
    """
    call_kinds = call_kinds or {}
    skip = set() if with_docstring else _docstring_ids(tree)
    out = []
    seen = set()
    seen_text = set()

    scalars = {}
    tables = {}
    for node in getattr(tree, "body", []):
        if not isinstance(node, ast.Assign) or len(node.targets) != 1:
            continue
        tgt = node.targets[0]
        if not isinstance(tgt, ast.Name):
            continue
        val = _const_value(node.value)
        if val is None:
            continue
        if isinstance(val, (dict, list, tuple)):
            tables[tgt.id] = val
        else:
            scalars[tgt.id] = val

    def lookup(table, key):
        if isinstance(table, dict):
            return table.get(key)
        if isinstance(table, (list, tuple)) and isinstance(key, int) and 0 <= key < len(table):
            return table[key]
        return None

    def resolve_node(node, depth=0):
        """沿常量名与字典下标链解出静态值; 解不出返回 None"""
        if depth > 4 or node is None:
            return None
        if isinstance(node, ast.Constant):
            return node.value
        if isinstance(node, ast.Name):
            if node.id in scalars:
                return scalars[node.id]
            return tables.get(node.id)
        if isinstance(node, ast.Subscript):
            base = resolve_node(node.value, depth + 1)
            if base is None:
                return None
            return lookup(base, _const_value(node.slice))
        if isinstance(node, ast.Call):
            lits = [a.value for a in node.args
                    if isinstance(a, ast.Constant) and isinstance(a.value, str)]
            if lits:
                return lits[-1]
        return None

    def resolve_str(node, depth=0):
        v = resolve_node(node, depth)
        return v if isinstance(v, str) else None

    def add(node, kind):
        if id(node) in skip or id(node) in seen:
            return
        if not isinstance(node.value, str) or not node.value.strip():
            return
        seen.add(id(node))
        out.append((node.value, kind))

    def add_text(text, kind):
        if not text or not text.strip() or text in seen_text:
            return
        seen_text.add(text)
        out.append((text, kind))

    def literals(node):
        """展开一个表达式里的字符串字面量 (含 f-string 的静态部分)"""
        for sub in ast.walk(node):
            if isinstance(sub, ast.Constant) and isinstance(sub.value, str):
                yield sub
            elif isinstance(sub, ast.JoinedStr):
                for v in sub.values:
                    if isinstance(v, ast.Constant) and isinstance(v.value, str):
                        yield v

    def call_name(node):
        fn = node.func
        if isinstance(fn, ast.Attribute):
            return fn.attr
        if isinstance(fn, ast.Name):
            return fn.id
        return None

    # 第一遍: 画字调用的实参, 并记下被引用的名字
    used = {}
    for node in ast.walk(tree):
        if not isinstance(node, ast.Call):
            continue
        name = call_name(node)
        if name not in DRAW_CALLS:
            continue
        kind = call_kinds.get(name)
        for kw in node.keywords:
            if kw.arg == "kind":
                k = resolve_str(kw.value)
                if k is not None:
                    kind = k
        for a in list(node.args) + [k.value for k in node.keywords]:
            for lit in literals(a):
                add(lit, kind)
            resolved = resolve_str(a)
            if resolved is not None:
                add_text(resolved, kind)
            for sub in ast.walk(a):
                if isinstance(sub, ast.Name):
                    used.setdefault(sub.id, set()).add(kind)

    # 第二遍: 只收被上面引用到的模块级常量与字典表条目
    for node in getattr(tree, "body", []):
        if not isinstance(node, ast.Assign) or len(node.targets) != 1:
            continue
        tgt = node.targets[0]
        if not isinstance(tgt, ast.Name) or tgt.id not in used:
            continue
        kinds = used[tgt.id]
        kind = next(iter(kinds)) if len(kinds) == 1 else None
        for lit in literals(node.value):
            add(lit, kind)
        for piece in _flat_strings(tables.get(tgt.id)):
            add_text(piece, kind)
    return out


def drawn_text_pairs(path, with_docstring=False, call_kinds=None):
    """
    抽出"会被画到画面上"的文本并带上它的字体键, 返回 [(文本, 字体键或 None)]

    只收画字调用的实参与被它们引用到的模块级常量: 场景模块里大量非上屏字面量
    (print 的 CLI 提示, 报错文案, argparse 的 help) 在等宽字体下必然"缺字形",
    会把真问题淹掉
    """
    with open(path, "r", encoding="utf-8") as f:
        tree = ast.parse(f.read(), filename=path)
    return list(_drawn_pairs(tree, with_docstring, call_kinds))


def check_by_kind(kinds, pairs, uniq):
    """--drawn-only 的体检: 每个字体键只检查真正用它的文本, 没有文本的键直接跳过"""
    rc = 0
    per_kind = {}
    for k in kinds:
        if k not in FONTS:
            print("[bad]  未知字体键 %s, 可用: %s" % (k, " ".join(FONTS)))
            rc |= 1
            continue
        per_kind[k] = []
    unknown_cjk = []
    unknown_ascii = []
    for t, kind in pairs:
        if kind is None:
            (unknown_cjk if _has_cjk(t) else unknown_ascii).append(t)
        elif kind in per_kind:
            per_kind[kind].append(t)
        else:
            print("[提示] 画字调用用了未登记的字体键 %s, 已跳过该段文本" % kind)
    for k in kinds:
        if k not in per_kind:
            continue
        got = list(per_kind[k])
        if k in CJK_KINDS:
            got += unknown_cjk + unknown_ascii
        else:
            # 等宽键不含中文: 未标键的中文不撞等宽键, 避免必然误报
            got += unknown_ascii
        seen = set()
        rows = []
        for t in got:
            if t not in seen:
                seen.add(t)
                rows.append(t)
        if not rows:
            print("[跳过] %-6s 没有用它画的中文或符号, 不做体检" % k)
            continue
        rc |= check(FONTS[k], k, rows)
    if unknown_cjk:
        print("[提示] %d 段未标字体键的中文文本只按中文字体键体检, 未撞等宽字体"
              % len(set(unknown_cjk)))
    if unknown_ascii:
        print("[提示] %d 段未标字体键的拉丁/符号文本按全部字体键体检"
              % len(set(unknown_ascii)))
    return rc


def texts_from_source(path, with_docstring=False, drawn_only=False):
    """
    用 ast 抽场景模块里的字符串字面量 (含 f-string 的静态部分), 默认跳过 docstring

    drawn_only 打开时再收一道: 只要画字调用的实参与模块级常量里的字面量, 精度更高,
    代价是"先存进局部变量再传给画字调用"的文本会漏掉, 所以它不是缺省行为
    场景代码里的拼接文本是体检盲区, ast 只能给字面量, 兜底靠渲染期审计
    """
    with open(path, "r", encoding="utf-8") as f:
        tree = ast.parse(f.read(), filename=path)
    skip = set() if with_docstring else _docstring_ids(tree)
    keep = _drawn_literal_ids(tree) if drawn_only else None
    out = []

    def walk(node):
        for child in ast.iter_child_nodes(node):
            if isinstance(child, ast.Constant) and isinstance(child.value, str):
                if id(child) not in skip and child.value.strip():
                    if keep is None or id(child) in keep:
                        out.append(child.value)
            elif isinstance(child, ast.JoinedStr):
                for v in child.values:
                    if isinstance(v, ast.Constant) and isinstance(v.value, str):
                        if v.value.strip() and (keep is None or id(v) in keep):
                            out.append(v.value)
            walk(child)

    walk(tree)
    return out


# 全部合法开关与选项, 缺省不做 argparse 是因为它还要接任意多个位置参数当待体检文本;
# 但"不认识的 token 到底是开关还是文本"必须分清, 否则拼错的开关会被当成文本,
# 体检一段错的字符串然后报绿灯. 这里显式列出合法集合来分这一刀.
KNOWN_FLAGS = ("--with-docstring", "--drawn-only", "--help", "-h")


def usage():
    return ("用法: check_text.py [待体检文本...] [选项]\n"
            "  --from-source <场景模块>   抽源码里的字符串字面量与字典常量表条目\n"
            "  --from-plan <plan.json>     抽 plan.json 里每屏的上屏文字\n"
            "  --drawn-only               只收画字调用的实参与被它引用的模块级常量\n"
            "  --with-docstring           连 docstring 一起收 (默认跳过)\n"
            "  --call-kind <名>=<字体键>   声明自定义封装用哪个字体键, 可重复给; 封装内混用多键需拆封装\n"
            "  --font <字体键>             只体检这一个字体键\n"
            "  退出码: 0 全部有字形; 1 有缺字形或没抽到文本; 2 用法错误")


def main():
    args = sys.argv[1:]
    if any(a in ("--help", "-h") for a in args):
        print(usage())
        return 0
    kinds = list(FONTS)
    texts = []
    sources = []
    pairs = []
    # 先整表扫一遍开关与 --call-kind: 它们可能写在 --from-source 之后, 边扫边判会漏掉
    with_docstring = "--with-docstring" in args
    drawn_only = "--drawn-only" in args
    call_kinds = {}
    for j, tok in enumerate(args):
        if tok == "--call-kind" and j + 1 < len(args) and "=" in args[j + 1]:
            cname, _, ckind = args[j + 1].partition("=")
            call_kinds[cname.strip()] = ckind
    i = 0
    while i < len(args):
        if args[i] == "--font":
            if i + 1 >= len(args):
                print("--font 需要一个字体键: %s" % " ".join(FONTS))
                return 2
            kinds = [args[i + 1]]
            i += 2
        elif args[i] == "--from-plan":
            if i + 1 >= len(args):
                print("--from-plan 需要 plan.json 路径")
                return 2
            try:
                got = texts_from_plan(args[i + 1])
            except (OSError, ValueError) as e:
                print("错误: 读 %s 失败: %s" % (args[i + 1], e))
                return 2
            sources.append(("--from-plan %s" % args[i + 1], got))
            i += 2
        elif args[i] == "--from-source":
            if i + 1 >= len(args):
                print("--from-source 需要场景模块路径")
                return 2
            src_path = args[i + 1]
            try:
                apply_source_fonts(src_path)
                if drawn_only:
                    # 这一档连字体键一起抽出来: 只有真正用 mono 画的中文才算缺字形,
                    # 拿中文文案去撞 mono 是纯噪声, 实测模板里 21 个汉字全是这种误报
                    pairs.extend(drawn_text_pairs(src_path, with_docstring, call_kinds))
                    sources.append(("--from-source %s --drawn-only" % src_path,
                                    [t for t, _k in pairs]))
                else:
                    sources.append(("--from-source %s" % src_path,
                                    texts_from_source(src_path, with_docstring, False)))
            except (OSError, ValueError, SyntaxError) as e:
                print("错误: 读 %s 失败: %s" % (src_path, e))
                return 2
            i += 2
        elif args[i] == "--with-docstring":
            i += 1
        elif args[i] == "--drawn-only":
            i += 1
        elif args[i] == "--call-kind":
            if i + 1 >= len(args) or "=" not in args[i + 1]:
                print("--call-kind 需要 NAME=KIND 形式, 例如 --call-kind caption=cnb")
                return 2
            cname, _, ckind = args[i + 1].partition("=")
            if ckind not in FONTS:
                print("--call-kind 的字体键 %s 不认识, 可用: %s" % (ckind, " ".join(FONTS)))
                return 2
            call_kinds[cname.strip()] = ckind
            i += 2
        elif args[i].startswith("-") and args[i] != "-":
            # 不认识的开关: 报用法错误而不是当文本. 这一刀是本脚本最容易踩的坑:
            # 拼错一个开关就体检了错的字符串, 结果几乎必然全过, 退出码 0, 假绿灯.
            if args[i] in KNOWN_FLAGS:
                i += 1
                continue
            print("不认识的选项: %s" % args[i])
            print(usage())
            return 2
        else:
            texts.append(args[i])
            i += 1

    rc = 0
    for name, got in sources:
        print("[%s] 抽到 %d 段文本" % (name, len(got)))
        if not got:
            print("  [提示] 没抽到文本: 检查 plan.json 的 scenes[].screens[].text 或源码里的字符串字面量")
            rc |= 1
        texts.extend(got)

    if not texts:
        texts = DEFAULT_TEXTS
        print("[提示] 未给文本与来源, 用内置样例")
    seen = set()
    uniq = []
    for t in texts:
        if t not in seen:
            seen.add(t)
            uniq.append(t)
    if not "".join(uniq).strip():
        print("[提示] 抽到的文本全是空白, 没有可体检的字符; 不当作通过, 防止空输入静默过关")
        return 1
    if pairs:
        # --drawn-only: 按抽到的字体键分组体检, 未标注字体键的按全部键体检
        return check_by_kind(kinds, pairs, uniq)
    for k in kinds:
        if k not in FONTS:
            print("[bad]  未知字体键 %s, 可用: %s" % (k, " ".join(FONTS)))
            rc |= 1
            continue
        rc |= check(FONTS[k], k, uniq)
    print()
    print("缺字形时不要硬写, 换成 ASCII 写法或换字体, 例如 iPr₂Zn 改成 iPr2Zn")
    print("ast 只覆盖字面量, 拼接出来的文本与从未执行的分支靠渲染期审计兜底")
    return rc


if __name__ == "__main__":
    sys.exit(main())
