# -*- coding: utf-8 -*-
"""vke 模板字幕屏内拍阈与 timing.py 播放表映射截断的回归测试.

覆盖:
  - vke caption 按屏内拍淡入: 3 拍短屏在阈拍后字幕非零 alpha 入场, 阈前整屏缺席
  - timing.py 闭合段映射按总小节数截断并告警, source_bars 与 bars 等长不变量
  - 整数播放表正常路径与超长播放表截断路径的 plan.json 长度一致性
"""
import importlib.util
import json
import os
import subprocess
import sys

import pytest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
AGENT = os.path.join(ROOT, "agent-video-driver")
SCRIPTS = os.path.join(AGENT, "scripts")
TEMPLATES = os.path.join(AGENT, "templates")

if SCRIPTS not in sys.path:
    sys.path.insert(0, SCRIPTS)

import canvas as cv  # noqa: E402


def _load_module(name, path):
    spec = importlib.util.spec_from_file_location(name, path)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def _bright_count(img, y0, y1):
    s = getattr(cv, "SS", 1)
    crop = img.crop((0, y0 * s, img.width, y1 * s)).convert("RGB")
    return sum(1 for r, g, b in crop.getdata()
               if 0.299 * r + 0.587 * g + 0.114 * b > 140)


# ----------------------------------------------------------------- vke 字幕
def _load_vke_scene(monkeypatch, tmp_path):
    monkeypatch.chdir(tmp_path)
    mod = _load_module("vke_scene_under_test",
                       os.path.join(TEMPLATES, "vke", "scene_module.py"))
    beat = mod.BEAT
    # 单幕单屏短屏, 屏长 3 拍, 屏起点固定在第 3 拍
    mod.SEG_OF = [0.0, 3 * beat, 6 * beat, mod.DUR]
    mod.SCREEN_COUNT = [1, 1, 1]
    return mod


def test_vke_caption_appears_after_screen_beat(monkeypatch, tmp_path):
    """短屏第 1.5 拍: 中英字幕都已入场, 字幕带内有非零亮度字形."""
    mod = _load_vke_scene(monkeypatch, tmp_path)
    beat = mod.BEAT
    s0 = 3 * beat
    c = cv.C()
    mod.caption(c, s0 + 1.5 * beat, "测试字幕", en="Test caption")
    c.settle_layers()
    assert _bright_count(c.img, 840, 990) > 20


def test_vke_caption_absent_before_threshold(monkeypatch, tmp_path):
    """短屏第 0.2 拍: 未到入场阈, 字幕带内不画字形."""
    mod = _load_vke_scene(monkeypatch, tmp_path)
    beat = mod.BEAT
    s0 = 3 * beat
    c = cv.C()
    mod.caption(c, s0 + 0.2 * beat, "测试字幕", en="Test caption")
    c.settle_layers()
    assert _bright_count(c.img, 840, 990) < 10


def test_vke_caption_source_uses_screen_local_beat():
    """源码口径: caption 以 t 入参按屏内拍起算, 不再接收幕内拍 lb."""
    src = open(os.path.join(TEMPLATES, "vke", "scene_module.py"), encoding="utf-8").read()
    assert "def caption(c, t, text," in src
    assert "caption(c, lb," not in src
    genre = open(os.path.join(TEMPLATES, "vke", "genre.md"), encoding="utf-8").read()
    assert "字幕入场阈按屏内拍" in genre


# ----------------------------------------------------------------- timing 映射
def test_timing_video_to_src_truncates_overflow():
    import timing
    segs = [(0, 0, 27), (27, 73, 2)]
    src = timing.video_to_src(segs, 24)
    assert len(src) == 24
    assert src == list(range(24))
    plan = timing.bars_plan_of(segs, 24)
    assert plan[0]["bars"] == 24
    assert plan[1]["bars"] == 0
    assert timing.source_map_ok(src, 24)
    assert not timing.source_map_ok(src[:-1], 24)


def test_timing_video_to_src_open_tail():
    import timing
    src = timing.video_to_src([(0, 0, None)], 24)
    assert src == list(range(24))


SCRIPT_MD = """## 01 钩子
| 屏号 | 屏文字 |
|:---:|:---|
| 1 | 第一屏文案内容占位说明 |
| 2 | 第二屏文案内容占位说明 |
## 02 展开
| 屏号 | 屏文字 |
|:---:|:---|
| 1 | 第三屏文案内容展开说明 |
"""


def _run_timing(tmp_path, *extra):
    script = tmp_path / "script.md"
    script.write_text(SCRIPT_MD, encoding="utf-8")
    js = tmp_path / "plan.json"
    md = tmp_path / "plan.md"
    cmd = [sys.executable, os.path.join(SCRIPTS, "timing.py"), str(script),
           "--bpm", "112.91", "--json", str(js), "--md", str(md)] + list(extra)
    res = subprocess.run(cmd, capture_output=True, text=True,
                         encoding="utf-8", errors="replace")
    return res, js


def test_timing_integer_bars_normal(tmp_path):
    res, js = _run_timing(tmp_path, "--bars", "24")
    assert res.returncode == 0, res.stdout + res.stderr
    plan = json.loads(js.read_text(encoding="utf-8"))
    assert plan["bars"] == 24
    assert plan["source_bars"] == list(range(24))
    assert plan["bars_plan"] is None


def test_timing_overflow_playback_table_truncated(tmp_path):
    res, js = _run_timing(tmp_path, "--bars", "1-27,74-75", "--source-bars", "75")
    assert res.returncode == 0, res.stdout + res.stderr
    assert "截断" in res.stdout
    plan = json.loads(js.read_text(encoding="utf-8"))
    assert len(plan["source_bars"]) == plan["bars"]
    assert plan["source_bars"] == list(range(plan["bars"]))
    assert plan["bars_plan"][0]["bars"] == plan["bars"]
