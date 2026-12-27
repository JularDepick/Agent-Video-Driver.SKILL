# -*- coding: utf-8 -*-
"""check_ink.py 回归测试: 非活跃分支跳过, 真低覆盖负例仍失败, 降采样帧自动换算 scale."""
import json
import os
import subprocess
import sys

from PIL import Image, ImageDraw

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SCRIPTS = os.path.join(ROOT, "agent-video-driver", "scripts")


def _run_ink(frame, blocks, *args):
    cmd = [sys.executable, os.path.join(SCRIPTS, "check_ink.py"),
           frame, "--blocks", blocks]
    cmd += list(args)
    return subprocess.run(cmd, capture_output=True, text=True,
                          encoding="utf-8", errors="replace")


def _write_blocks(tmp_path, blocks, unresolved=None, design_w=400, name="blocks.json"):
    payload = {"canvas": {"w": design_w}, "blocks": blocks,
               "unresolved": unresolved or []}
    path = tmp_path / name
    path.write_text(json.dumps(payload, ensure_ascii=False), encoding="utf-8")
    return str(path)


def _frame(tmp_path, width, height, rects, name="frame.png"):
    img = Image.new("RGB", (width, height), (20, 20, 30))
    if rects:
        draw = ImageDraw.Draw(img)
        for box in rects:
            draw.rectangle(box, fill=(240, 240, 240))
    path = tmp_path / name
    img.save(str(path))
    return str(path)


def _block(line, text, rect, tags, func="s_one"):
    return {"line": line, "func": func, "call": "text", "text": text,
            "size": 40, "rect": {"left": rect[0], "top": rect[1],
                                  "right": rect[2], "bottom": rect[3]},
            "tags": tags}


def test_inactive_exclusive_branch_skipped(tmp_path):
    """同函数互斥分支: 通过框所在分支外的兄弟分支框按非活性跳过, 不计失败."""
    frame = _frame(tmp_path, 400, 300, [[70, 70, 190, 110]])
    a = _block(1, "分支一", (60, 60, 200, 120), ["('in', 7)"])
    b = _block(2, "分支二", (60, 160, 200, 220), ["('else', 7)"])
    blocks = _write_blocks(tmp_path, [a, b])
    res = _run_ink(frame, blocks)
    assert res.returncode == 0, res.stdout + res.stderr
    assert "非活跃分支" in res.stdout


def test_blank_frame_still_fails_when_no_passing_sibling(tmp_path):
    """全暗帧没有任何通过框时, 互斥分支框不豁免, 真低覆盖仍判失败."""
    frame = _frame(tmp_path, 400, 300, [])
    a = _block(1, "分支一", (60, 60, 200, 120), ["('in', 7)"])
    b = _block(2, "分支二", (60, 160, 200, 220), ["('else', 7)"])
    blocks = _write_blocks(tmp_path, [a, b])
    res = _run_ink(frame, blocks)
    assert res.returncode == 1
    assert "不达标" in res.stdout
    assert "[非活跃分支]" not in res.stdout


def test_auto_scale_downsampled_frame(tmp_path):
    """帧宽 480 / 设计宽 1080 自动换算 scale, 设计坐标框落到正确像素位置;
    若按 scale=1.0 错位量测, 框内是暗帧会判失败."""
    design_w = 1080
    frame = _frame(tmp_path, 480, 270, [[53, 27, 160, 53]], name="ds.png")
    block = _block(1, "降采样文字", (120, 60, 360, 120), [])
    blocks = _write_blocks(tmp_path, [block], design_w=design_w)
    res = _run_ink(frame, blocks)
    assert res.returncode == 0, res.stdout + res.stderr
    assert "通过" in res.stdout


def test_cross_function_inactive_skipped(tmp_path):
    """本帧通过框属于幕 A, 其他幕函数的失败框按跨幕非活跃跳过, 不计失败."""
    frame = _frame(tmp_path, 400, 300, [[70, 70, 190, 110]], name="cross.png")
    a = _block(1, "幕甲文字", (60, 60, 200, 120), [], func="s_one")
    b = _block(2, "幕乙文字", (60, 160, 200, 220), [], func="s_other")
    blocks = _write_blocks(tmp_path, [a, b])
    res = _run_ink(frame, blocks)
    assert res.returncode == 0, res.stdout + res.stderr
    assert "[非活跃分支]" in res.stdout


def test_blank_frame_cross_function_still_fails(tmp_path):
    """全暗帧没有任何通过框时, 跨幕框也不豁免, 真低覆盖仍判失败."""
    frame = _frame(tmp_path, 400, 300, [], name="crossblank.png")
    a = _block(1, "幕甲文字", (60, 60, 200, 120), [], func="s_one")
    b = _block(2, "幕乙文字", (60, 160, 200, 220), [], func="s_other")
    blocks = _write_blocks(tmp_path, [a, b])
    res = _run_ink(frame, blocks)
    assert res.returncode == 1
    assert "不达标" in res.stdout
    assert "[非活跃分支]" not in res.stdout


def test_explicit_scale_overrides_auto(tmp_path):
    """显式 --scale 优先于帧宽/设计宽推导."""
    frame = _frame(tmp_path, 400, 300, [[70, 70, 190, 110]], name="ex.png")
    block = _block(1, "显式缩放", (70, 70, 190, 110), [])
    blocks = _write_blocks(tmp_path, [block], design_w=400)
    res = _run_ink(frame, blocks, "--scale", "1.0")
    assert res.returncode == 0, res.stdout + res.stderr
