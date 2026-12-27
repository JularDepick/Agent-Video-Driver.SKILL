# -*- coding: utf-8 -*-
"""check_layout.py / check_ink.py 回归测试.

用 subprocess 调脚本, 对退出码, 文本输出与落盘 JSON 做断言, 覆盖 Tuple 解包画布、
字典下标文案、封装调用未解析不崩溃、链式守卫互斥、画布不可信硬中止、硬撞判定,
以及 check_ink 的达标 / 不达标 / 跳过 / 未解析四类出口.
"""
import json
import os
import subprocess
import sys

import pytest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SCRIPTS = os.path.join(ROOT, "agent-video-driver", "scripts")

SCENE_TUPLE = '''# -*- coding: utf-8 -*-
W, H = 1080, 1920


def tval(name, fallback):
    return fallback


W = tval("W", W)
H = tval("H", H)


def s_title(c, t):
    c.text((W / 2, 300), "竖屏标题", 60, TXT, 1.0, anchor="mm")
    c.text((W * 0.06 + 74, H * 0.118), "小标题注记", 30, TXT, 1.0, anchor="lm")
'''

SCENE_DICT = '''# -*- coding: utf-8 -*-
W, H = 1920, 1080

SCREEN_TEXT = {
    1: ("首屏主标题", "First title"),
    2: ("第二屏正文", "Second body"),
}


def s_one(c, t):
    c.text_cap((W / 2, 420), SCREEN_TEXT[1][0], 60, TXT, 1.0,
               cap="center", halign="m")
    c.text((W / 2, 590), SCREEN_TEXT[2][1], 30, TXT, 1.0, anchor="mm")
'''

SCENE_WRAPPER = '''# -*- coding: utf-8 -*-
W, H = 1920, 1080


def s_one(c, t):
    c.text((200, 200), "直连文字", 40, TXT, 1.0, anchor="lm")
    c.disc_label((200, 400), "封装标签", 28)
'''

SCENE_MULTI = '''# -*- coding: utf-8 -*-
W, H = 1920, 1080


def sub(t):
    return 0


def s_multi(c, t):
    if sub(t) == 0:
        c.text((960, 420), "屏一标题", 60, TXT, 1.0, anchor="mm")
        return
    if sub(t) == 1:
        c.text((960, 420), "屏二标题", 60, TXT, 1.0, anchor="mm")
        return
    c.text((960, 420), "屏三标题", 60, TXT, 1.0, anchor="mm")
'''

SCENE_HIT = '''# -*- coding: utf-8 -*-
W, H = 1920, 1080


def s_one(c, t):
    c.text((960, 420), "甲字标题", 60, TXT, 1.0, anchor="mm")
    c.text((960, 420), "乙字标题", 60, TXT, 1.0, anchor="mm")
'''

SCENE_CHAIN = '''# -*- coding: utf-8 -*-
W, H = 1920, 1080


def s_one(c, t):
    if t == 1:
        c.text((960, 420), "分支一", 60, TXT, 1.0, anchor="mm")
    elif t == 2:
        c.text((960, 420), "分支二", 60, TXT, 1.0, anchor="mm")
    else:
        c.text((960, 420), "兜底分支", 60, TXT, 1.0, anchor="mm")
'''

SCENE_LOCALS = '''# -*- coding: utf-8 -*-
W, H = 1920, 1080


def s_one(c, t):
    x0, y0, x1, y1 = 460, 660, 1460, 340
    cx, cy, r = 960, 470, 120
    size = cv.fit_size("局部绑定字号", 600, kind="cnb")
    c.text((cx, cy), "局部坐标文字", size, TXT, 1.0, anchor="mm")
'''

SCENE_NOCANVAS = '''# -*- coding: utf-8 -*-


def s_one(c, t):
    c.text((200, 200), "没有画幅常量", 40, TXT, 1.0, anchor="lm")
'''


def _write_scene(tmp_path, source, name="scene_module.py"):
    path = tmp_path / name
    path.write_text(source, encoding="utf-8")
    return str(path)


def _run_layout(scene, *args, json_path=None):
    cmd = [sys.executable, os.path.join(SCRIPTS, "check_layout.py"), scene]
    cmd += list(args)
    if json_path:
        cmd += ["--json", json_path]
    return subprocess.run(cmd, capture_output=True, text=True,
                           encoding="utf-8", errors="replace")


def _run_ink(frame, blocks, *args):
    cmd = [sys.executable, os.path.join(SCRIPTS, "check_ink.py"),
           frame, "--blocks", blocks]
    cmd += list(args)
    return subprocess.run(cmd, capture_output=True, text=True,
                           encoding="utf-8", errors="replace")


def _write_blocks(tmp_path, blocks, unresolved=None, name="blocks.json"):
    payload = {"blocks": blocks, "unresolved": unresolved or []}
    path = tmp_path / name
    path.write_text(json.dumps(payload, ensure_ascii=False), encoding="utf-8")
    return str(path)


def _ink_frame(tmp_path, ink, name="frame.png"):
    from PIL import Image, ImageDraw
    img = Image.new("RGB", (400, 300), (20, 20, 30))
    if ink:
        draw = ImageDraw.Draw(img)
        draw.rectangle([70, 70, 190, 110], fill=(240, 240, 240))
    path = tmp_path / name
    img.save(str(path))
    return str(path)


VALID_BLOCK = {"line": 1, "func": "s_one", "call": "text", "text": "标签",
               "size": 40, "rect": {"left": 60, "top": 60, "right": 200,
                                    "bottom": 120}, "source": ""}


def test_tuple_unpack_canvas_size(tmp_path):
    """Tuple 解包 W/H 要被解析, 后续 Call 包裹不得覆盖成不可解节点 (whatif I1)."""
    scene = _write_scene(tmp_path, SCENE_TUPLE)
    layout_json = str(tmp_path / "layout.json")
    res = _run_layout(scene, "--json", layout_json)
    assert res.returncode == 0, res.stdout + res.stderr
    data = json.load(open(layout_json, encoding="utf-8"))
    assert data["canvas"]["w"] == 1080
    assert data["canvas"]["h"] == 1920
    assert data["canvas"]["unreliable"] is False
    texts = [b["text"] for b in data["blocks"]]
    assert "竖屏标题" in texts and "小标题注记" in texts


def test_dict_subscript_text_resolved(tmp_path):
    """字典常量下标取文案要进几何体检 (vke-nobel ISS-04 版面侧)."""
    scene = _write_scene(tmp_path, SCENE_DICT)
    layout_json = str(tmp_path / "layout.json")
    res = _run_layout(scene, "--json", layout_json)
    assert res.returncode == 0, res.stdout + res.stderr
    data = json.load(open(layout_json, encoding="utf-8"))
    texts = [b["text"] for b in data["blocks"]]
    assert "首屏主标题" in texts
    assert "Second body" in texts
    assert data["unresolved"] == []


def test_wrapper_unresolved_no_crash(tmp_path):
    """未识别封装进未解析清单并带 source 片段, 不抛 KeyError 截断报告 (network Issue 1)."""
    scene = _write_scene(tmp_path, SCENE_WRAPPER)
    layout_json = str(tmp_path / "layout.json")
    res = _run_layout(scene, "--json", layout_json)
    assert res.returncode == 0, res.stdout + res.stderr
    assert "KeyError" not in res.stdout + res.stderr
    data = json.load(open(layout_json, encoding="utf-8"))
    calls = [u["call"] for u in data["unresolved"]]
    assert "disc_label" in calls
    entry = next(u for u in data["unresolved"] if u["call"] == "disc_label")
    assert entry.get("source")


def test_chained_guards_not_hard_hit(tmp_path):
    """链式守卫 return 收尾: 兜底语句是每条守卫的 after 侧, 互斥分支只进 branch 清单 (deepseek S3)."""
    scene = _write_scene(tmp_path, SCENE_MULTI)
    layout_json = str(tmp_path / "layout.json")
    res = _run_layout(scene, "--json", layout_json)
    assert res.returncode == 0, res.stdout + res.stderr
    data = json.load(open(layout_json, encoding="utf-8"))
    assert data["collisions"] == []
    assert len(data["branch_collisions"]) == 3


def test_elif_chain_branches_not_hard_hit(tmp_path):
    """if/elif/else 链各互斥分支同位置重叠, 全部进分支清单, 不判硬撞也不报太挤."""
    scene = _write_scene(tmp_path, SCENE_CHAIN)
    layout_json = str(tmp_path / "layout.json")
    res = _run_layout(scene, "--json", layout_json)
    assert res.returncode == 0, res.stdout + res.stderr
    data = json.load(open(layout_json, encoding="utf-8"))
    assert data["collisions"] == []
    assert data["tight"] == []
    assert len(data["branch_collisions"]) == 3


def test_local_var_coords_and_fit_size_resolved(tmp_path):
    """函数内元组解包局部变量与局部绑定的 fit_size 字号要回溯到几何, 不进未解析."""
    scene = _write_scene(tmp_path, SCENE_LOCALS)
    layout_json = str(tmp_path / "layout.json")
    res = _run_layout(scene, "--json", layout_json)
    assert res.returncode == 0, res.stdout + res.stderr
    data = json.load(open(layout_json, encoding="utf-8"))
    assert len(data["blocks"]) == 1
    assert data["unresolved"] == []
    rect = data["blocks"][0]["rect"]
    assert rect["left"] < 960 < rect["right"]
    assert rect["top"] < 470 < rect["bottom"]


def test_hard_collision_reports_exit1(tmp_path):
    """同函数同位置两个文本块墨迹框相交, 判硬撞并退出 1."""
    scene = _write_scene(tmp_path, SCENE_HIT)
    layout_json = str(tmp_path / "layout.json")
    res = _run_layout(scene, "--json", layout_json)
    assert res.returncode == 1
    data = json.load(open(layout_json, encoding="utf-8"))
    assert len(data["collisions"]) == 1


def test_missing_canvas_reports_unreliable(tmp_path):
    """场景/theme 都没给 W/H 时, 越界判据不可信, 警告并退出 1, 不静默回落默认画幅 (whatif I3)."""
    scene = _write_scene(tmp_path, SCENE_NOCANVAS)
    layout_json = str(tmp_path / "layout.json")
    res = _run_layout(scene, "--json", layout_json)
    assert res.returncode == 1
    assert "画幅常量 W/H 未在场景模块或 theme.py 解析到" in res.stdout
    data = json.load(open(layout_json, encoding="utf-8"))
    assert data["canvas"]["unreliable"] is True


def test_width_height_override_recovers_canvas(tmp_path):
    """--width/--height 显式指定后画布可信, 退出 0."""
    scene = _write_scene(tmp_path, SCENE_NOCANVAS)
    layout_json = str(tmp_path / "layout.json")
    res = _run_layout(scene, "--width", "1080", "--height", "1920",
                      "--json", layout_json)
    assert res.returncode == 0, res.stdout + res.stderr
    data = json.load(open(layout_json, encoding="utf-8"))
    assert data["canvas"]["w"] == 1080
    assert data["canvas"]["h"] == 1920
    assert data["canvas"]["unreliable"] is False


def test_ink_pass_on_bright_text(tmp_path):
    """框内亮块覆盖率达标, 退出 0."""
    frame = _ink_frame(tmp_path, ink=True)
    blocks = _write_blocks(tmp_path, [VALID_BLOCK])
    res = _run_ink(frame, blocks)
    assert res.returncode == 0, res.stdout + res.stderr
    assert "通过" in res.stdout


def test_ink_fail_on_blank_frame(tmp_path):
    """全暗帧框内无墨迹, 不达标退出 1."""
    frame = _ink_frame(tmp_path, ink=False)
    blocks = _write_blocks(tmp_path, [VALID_BLOCK])
    res = _run_ink(frame, blocks)
    assert res.returncode == 1
    assert "不达标" in res.stdout


def test_ink_inverted_rect_skipped(tmp_path):
    """反向 rect 进跳过清单, 不参与判定也不崩."""
    frame = _ink_frame(tmp_path, ink=True, name="frame2.png")
    bad = dict(VALID_BLOCK)
    bad["rect"] = {"left": 200, "top": 60, "right": 60, "bottom": 120}
    blocks = _write_blocks(tmp_path, [VALID_BLOCK, bad])
    res = _run_ink(frame, blocks)
    assert res.returncode == 0, res.stdout + res.stderr
    assert "反向" in res.stdout
    assert "跳过" in res.stdout


def test_ink_unresolved_default_warns(tmp_path):
    """未解析清单缺省只告警, 不并入退出 1."""
    frame = _ink_frame(tmp_path, ink=True, name="frame3.png")
    blocks = _write_blocks(tmp_path, [VALID_BLOCK],
                            unresolved=[{"line": 2, "call": "text",
                                         "why": "位置算不出数值",
                                         "source": "c.text((x, y), v, 30)"}])
    res = _run_ink(frame, blocks)
    assert res.returncode == 0, res.stdout + res.stderr
    assert "未解析" in res.stdout


def test_ink_unresolved_strict_reports_exit1(tmp_path):
    """--strict-unresolved 把未解析清单并入失败, 退出 1."""
    frame = _ink_frame(tmp_path, ink=True, name="frame4.png")
    blocks = _write_blocks(tmp_path, [VALID_BLOCK],
                            unresolved=[{"line": 2, "call": "text",
                                         "why": "位置算不出数值",
                                         "source": "c.text((x, y), v, 30)"}])
    res = _run_ink(frame, blocks, "--strict-unresolved")
    assert res.returncode == 1
    assert "未解析" in res.stdout
