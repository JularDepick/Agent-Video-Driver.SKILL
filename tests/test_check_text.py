# -*- coding: utf-8 -*-
"""check_text.py 字形体检回归测试: 未标键中文不撞等宽键, 字典常量可解析, 真缺字形仍报错."""
import json
import os
import subprocess
import sys

import pytest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SCRIPTS = os.path.join(ROOT, "agent-video-driver", "scripts")
CHECK_TEXT = os.path.join(SCRIPTS, "check_text.py")


def _run(*args):
    cmd = [sys.executable, CHECK_TEXT] + list(args)
    return subprocess.run(cmd, capture_output=True, text=True,
                          encoding="utf-8", errors="replace")


def _write_scene(tmp_path, body):
    path = tmp_path / "scene_module.py"
    path.write_text(body, encoding="utf-8")
    return str(path)


SCENE_CJK_UNKNOWN = """# -*- coding: utf-8 -*-

TAG_TEXT = "架空推演"
PROTO = {"layer": "网际层", "label": "Network Layer"}


def draw(c):
    c.text((10, 20), TAG_TEXT, 24, None, 1.0, anchor="mm")
    c.text((30, 40), PROTO["layer"], 24, None, 1.0, anchor="mm")
    c.text((50, 60), PROTO["label"], 24, None, 1.0, anchor="mm")
"""


def test_ascii_text_passes():
    res = _run("Hello World 123 Protocol")
    assert res.returncode == 0, res.stdout + res.stderr
    assert "[ok]" in res.stdout


def test_real_missing_glyph_still_fails():
    tofu = chr(0xE001)
    res = _run("--font", "cnb", tofu)
    assert res.returncode == 1, res.stdout + res.stderr
    assert "U+E001" in res.stdout


def test_unknown_flag_is_usage_error():
    res = _run("--drawn-bogus")
    assert res.returncode == 2, res.stdout + res.stderr
    assert "不认识的选项" in res.stdout


def test_call_kind_unknown_key_is_usage_error():
    res = _run("--call-kind", "caption=nope", "普通文本")
    assert res.returncode == 2, res.stdout + res.stderr


def test_drawn_only_unknown_cjk_not_false_positive_on_mono(tmp_path):
    """未标字体键的中文常量不得在 mono/monor 键上报缺字形 (whatif-babies I2, network-protocols Issue 2)."""
    src = _write_scene(tmp_path, SCENE_CJK_UNKNOWN)
    res = _run("--from-source", src, "--drawn-only")
    assert res.returncode == 0, res.stdout + res.stderr
    for line in res.stdout.splitlines():
        assert not line.startswith("[bad]  mono"), res.stdout
        assert not line.startswith("[bad]  monor"), res.stdout
    assert "未标字体键的中文文本只按中文字体键体检" in res.stdout


def test_dict_constant_entries_resolved(tmp_path):
    """字典常量表下标为字面量时, 条目字符串进体检 (vke-nobel ISS-04)."""
    sys.path.insert(0, SCRIPTS)
    import check_text as ct

    src = _write_scene(tmp_path, SCENE_CJK_UNKNOWN)
    pairs = dict(ct.drawn_text_pairs(src, False, {}))
    assert "架空推演" in pairs
    assert "网际层" in pairs
    assert "Network Layer" in pairs


def test_plan_ascii_text_passes(tmp_path):
    plan = tmp_path / "plan.json"
    plan.write_text(json.dumps({"scenes": [{"screens": [{"text": "Protocol overview"}]}]},
                               ensure_ascii=False), encoding="utf-8")
    res = _run("--from-plan", str(plan))
    assert res.returncode == 0, res.stdout + res.stderr


def test_nix_defaults_scans_font_subdirectories(tmp_path, monkeypatch):
    """非 Windows 缺省字体表要递归找到 Noto CJK 等子目录里的字体文件."""
    sys.path.insert(0, SCRIPTS)
    import font_paths

    noto = tmp_path / "opentype" / "noto"
    dejavu = tmp_path / "truetype" / "dejavu"
    noto.mkdir(parents=True)
    dejavu.mkdir(parents=True)
    for p in (noto / "NotoSansCJK-Bold.ttc", noto / "NotoSansCJK-Regular.ttc",
              dejavu / "DejaVuSansMono-Bold.ttf", dejavu / "DejaVuSansMono.ttf"):
        p.write_bytes(b"")
    monkeypatch.setattr(font_paths, "_NIX_DIRS",
                        (str(tmp_path / "missing"), str(tmp_path)))
    got = font_paths._nix_defaults()
    assert got["cnb"] == str(noto / "NotoSansCJK-Bold.ttc")
    assert got["cn"] == str(noto / "NotoSansCJK-Regular.ttc")
    assert got["mono"] == str(dejavu / "DejaVuSansMono-Bold.ttf")
    assert got["monor"] == str(dejavu / "DejaVuSansMono.ttf")


def test_plan_empty_text_is_failure(tmp_path):
    plan = tmp_path / "plan.json"
    plan.write_text(json.dumps({"scenes": []}, ensure_ascii=False), encoding="utf-8")
    res = _run("--from-plan", str(plan))
    assert res.returncode == 1, res.stdout + res.stderr
    assert "没抽到文本" in res.stdout
