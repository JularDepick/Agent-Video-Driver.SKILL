# -*- coding: utf-8 -*-
"""可重复运行的静态与轻量冒烟测试.

覆盖: 脚本可编译, 预设与风格牌堆一致性, 旧 BPM 残留, SKILL.md 字符上限,
环境探测 (ffmpeg 不在 PATH 时跳过). 重渲染, 音频合成与编码封装的重链路
按 references/workflow.md 在 temp/ 沙盒手动跑, 不在本套件内重复.
"""
import os
import py_compile
import shutil
import subprocess
import sys

import pytest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SCRIPTS = os.path.join(ROOT, "agent-video-driver", "scripts")
REFS = os.path.join(ROOT, "agent-video-driver", "references")
SKILL_MD = os.path.join(ROOT, "agent-video-driver", "SKILL.md")

SKILL_CHAR_LIMIT = 8192


def _run(script, *args):
    cmd = [sys.executable, os.path.join(SCRIPTS, script)] + list(args)
    return subprocess.run(cmd, capture_output=True, text=True,
                          encoding="utf-8", errors="replace")


def test_all_scripts_compile():
    scripts = [f for f in os.listdir(SCRIPTS) if f.endswith(".py")]
    assert scripts, "scripts 目录没有 .py 文件"
    for name in scripts:
        py_compile.compile(os.path.join(SCRIPTS, name), doraise=True)


def test_presets_check():
    res = _run("presets.py", "--check")
    assert res.returncode == 0, res.stdout + res.stderr


def test_style_lottery_check():
    res = _run("style_lottery.py", "--check")
    assert res.returncode == 0, res.stdout + res.stderr


def test_no_stale_bpm():
    """旧版 vke 实测 BPM 112.89 不得残留在脚本与 references 中."""
    leftovers = []
    for base in (SCRIPTS, REFS):
        for name in os.listdir(base):
            path = os.path.join(base, name)
            if not os.path.isfile(path):
                continue
            try:
                text = open(path, encoding="utf-8").read()
            except (UnicodeDecodeError, OSError):
                continue
            if "112.89" in text:
                leftovers.append(path)
    assert not leftovers, "发现旧 BPM 残留: %s" % leftovers


def test_skill_markdown_char_limit():
    text = open(SKILL_MD, encoding="utf-8").read()
    assert len(text) <= SKILL_CHAR_LIMIT, (
        "SKILL.md %d 字符, 超过上限 %d" % (len(text), SKILL_CHAR_LIMIT))


@pytest.mark.skipif(shutil.which("ffmpeg") is None,
                    reason="ffmpeg 不在 PATH, 跳过环境探测")
def test_check_env():
    res = _run("check_env.py")
    assert res.returncode == 0, res.stdout + res.stderr


def test_check_audio_no_false_clip_on_stereo(tmp_path):
    """立体声双声道 0.89 正弦不得被混单后误报削波."""
    if shutil.which("ffmpeg") is None:
        pytest.skip("ffmpeg 不在 PATH")
    import math
    import struct
    import wave

    path = tmp_path / "stereo.wav"
    n = 48000
    frames = b"".join(
        struct.pack("<hh", int(0.89 * 32767 * math.sin(2 * math.pi * 440 * i / n)),
                    int(0.89 * 32767 * math.sin(2 * math.pi * 440 * i / n)))
        for i in range(n))
    with wave.open(str(path), "wb") as w:
        w.setnchannels(2)
        w.setsampwidth(2)
        w.setframerate(n)
        w.writeframes(frames)
    res = _run("check_audio.py", str(path))
    assert "削波样本 0" in res.stdout, res.stdout + res.stderr


def test_integrated_lufs_linear_gain():
    """BS.1770 响度计: 6 dB 线性增益应让集成响度正好变化 6 LU, 且不依赖声道数混缩."""
    np = pytest.importorskip("numpy")
    if SCRIPTS not in sys.path:
        sys.path.insert(0, SCRIPTS)
    import dsp

    sr = 48000
    t = np.arange(sr * 2) / sr
    base = 0.08 * np.sin(2 * np.pi * 440 * t) + 0.04 * np.sin(2 * np.pi * 880 * t)
    st = np.stack([base, base])
    l0 = dsp.integrated_lufs(st, sr)
    l1 = dsp.integrated_lufs(st * (10.0 ** (6.0 / 20.0)), sr)
    assert l0 == l0 and l1 == l1
    assert abs((l1 - l0) - 6.0) < 0.05, (l0, l1)
