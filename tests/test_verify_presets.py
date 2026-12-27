# -*- coding: utf-8 -*-
"""验收口径与预设口径修复的可复跑测试.

覆盖: 锚点容差单源, 复合黑场判据分类, whatif 免责句一致性与兜底屏数,
vke 时长与采样率口径, 编码前第二道帧闸, 判据分档文档与未解析项留痕标准.
需要 ffmpeg 的用例在 ffmpeg 不可用时跳过.
"""
import importlib.util
import os
import re
import shutil
import subprocess
import sys

import pytest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
AGENT = os.path.join(ROOT, "agent-video-driver")
SCRIPTS = os.path.join(AGENT, "scripts")
REFS = os.path.join(AGENT, "references")
TEMPLATES = os.path.join(AGENT, "templates")

if SCRIPTS not in sys.path:
    sys.path.insert(0, SCRIPTS)

import video_conf  # noqa: E402


def _read(path):
    with open(path, encoding="utf-8") as f:
        return f.read()


def _load_module(name, path):
    spec = importlib.util.spec_from_file_location(name, path)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def test_anchor_tolerance_single_source():
    """锚点容差只取 video_conf.ANCHOR_FRAME_TOLERANCE, qa.py 引用同一常量."""
    assert video_conf.ANCHOR_FRAME_TOLERANCE == 1
    import qa
    assert qa.ANCHOR_FRAME_TOL == video_conf.ANCHOR_FRAME_TOLERANCE
    qa_src = _read(os.path.join(SCRIPTS, "qa.py"))
    assert "aligned = anchor_off <= ANCHOR_FRAME_TOL" in qa_src
    assert "aligned = peak_f == f0" not in qa_src


def test_check_black_classifies_blank_and_dark():
    """纯黑帧判真空场; 暗底但色数与饱和度达标的帧判暗底构图."""
    np = pytest.importorskip("numpy")
    import check_black

    black = np.zeros((100, 100, 3), dtype=np.float32)
    verdict, _, kind = check_black.classify(
        {"mean": float(_qa_luma(black)), "uniq": 1, "sat": 0.0})
    assert kind == "blank"

    # 深蓝渐变底加琥珀色块: 低亮度, 但色数与饱和度都达标
    yy, xx = np.mgrid[0:100, 0:100]
    rich = np.zeros((100, 100, 3), dtype=np.float32)
    rich[..., 0] = 5 + xx / 100.0 * 15
    rich[..., 1] = 10 + yy / 100.0 * 20
    rich[..., 2] = 20 + (xx + yy) / 200.0 * 25
    rich[20:40, 20:40] = (232, 190, 92)
    met = {"mean": float(_qa_luma(rich)), "uniq": _qa_uniq(rich.astype(np.uint8)),
           "sat": _qa_sat(rich)}
    verdict, _, kind = check_black.classify(met)
    assert kind == "dark", met


def _qa_luma(a):
    return (0.299 * a[..., 0] + 0.587 * a[..., 1] + 0.114 * a[..., 2]).mean()


def _qa_uniq(a):
    import qa
    return qa.uniq_colors(a)


def _qa_sat(a):
    import qa
    return qa.mean_sat(a)


@pytest.mark.skipif(shutil.which("ffmpeg") is None, reason="ffmpeg 不在 PATH")
def test_check_black_video_exit_codes(tmp_path):
    """纯黑成片退出 1; 带内容成片退出 0; 用法错误退出 2."""
    black = tmp_path / "black.mp4"
    content = tmp_path / "content.mp4"
    subprocess.run(["ffmpeg", "-hide_banner", "-f", "lavfi", "-i",
                    "color=black:s=320x240:d=2", "-pix_fmt", "yuv420p", "-y", str(black)],
                   check=True, capture_output=True)
    subprocess.run(["ffmpeg", "-hide_banner", "-f", "lavfi", "-i",
                    "testsrc=s=320x240:d=2", "-pix_fmt", "yuv420p", "-y", str(content)],
                   check=True, capture_output=True)

    import check_black
    assert check_black.main([str(black)]) == 1
    assert check_black.main([str(content)]) == 0
    with pytest.raises(SystemExit) as exc:
        check_black.main([])
    assert exc.value.code == 2


def test_whatif_disclaimer_consistency():
    """theme.py 的 DISCLAIMER_LINES 拼接归一化后与 DISCLAIMER 一致, 不漏字."""
    theme = _load_module("whatif_theme", os.path.join(TEMPLATES, "whatif", "theme.py"))
    joined = "".join(theme.DISCLAIMER_LINES)

    def normalize(text):
        return re.sub(r"[\s.,，。、;；:：]", "", text)

    assert normalize(theme.DISCLAIMER) == normalize(joined)
    assert "片中国家组合" not in joined
    assert "片中的国家组合" in joined


def test_whatif_fallback_disclaimer_typo_fixed():
    """scene_module.py 的回退免责句同样补上"的", 不沿用错字."""
    src = _read(os.path.join(TEMPLATES, "whatif", "scene_module.py"))
    assert "片中国家组合" not in src
    assert "片中的国家组合" in src


def test_whatif_screen_count_matches_skeleton():
    """兜底 SCREEN_COUNT 与骨架 SCENES 幕数自洽, 每幕至少 1 屏."""
    theme = _load_module("whatif_theme", os.path.join(TEMPLATES, "whatif", "theme.py"))
    scene_src = _read(os.path.join(TEMPLATES, "whatif", "scene_module.py"))
    n_scenes = len(re.findall(r"^def s_", scene_src, re.MULTILINE))
    assert len(theme.SCREEN_COUNT) == n_scenes
    assert all(v >= 1 for v in theme.SCREEN_COUNT)


def test_vke_duration_range_unified():
    """vke 时长档统一为 45 到 160 秒, genre.md 不再保留 1 到 2.6 分钟的旧区间."""
    genre = _read(os.path.join(TEMPLATES, "vke", "genre.md"))
    preset = _read(os.path.join(TEMPLATES, "vke", "preset.md"))
    assert "1 到 2.6 分钟" not in genre
    assert "45 到 160 秒" in genre
    assert "45 到 160 秒" in preset


def test_vke_audio_sample_rate_口径():
    """中间件 score.wav 保留源采样率, 48 kHz 上采发生在混音编码链路."""
    audio = _read(os.path.join(TEMPLATES, "vke", "audio.md"))
    cut = _read(os.path.join(SCRIPTS, "cut_music.py"))
    assert "保留源采样率" in audio
    assert "we-never.mp3 -ac 2 audio/score.wav" in audio
    assert "mp3 -ar 48000" not in audio
    assert "保留源采样率" in cut
    assert "48 kHz" in cut


def test_assemble_core_has_second_frame_gate():
    """编码入口存在第二道帧字节闸, 两道闸的字节统计都进状态文件."""
    src = _read(os.path.join(SCRIPTS, "assemble_core.py"))
    assert "def frame_byte_stats" in src
    assert src.count("frame_byte_stats(") >= 3
    assert '"passes": 2' in src
    assert "frame_gate" in src


def test_audio_engine_tiers_present():
    """客观判据分三档: 全路线硬门槛, 自产配乐专属, 剪段路线豁免."""
    src = _read(os.path.join(REFS, "audio-engine.md"))
    for marker in ("全路线硬门槛", "自产配乐专属参考项", "预设 BGM 剪段路线豁免项"):
        assert marker in src, marker


def test_verification_unresolved_trace_section():
    """验收文档含未解析项人工核对留痕标准与记录模板."""
    src = _read(os.path.join(REFS, "verification.md"))
    assert "未解析项人工核对留痕标准" in src
    assert "未解析项不计入通过项" in src
    assert "check_artifacts.py" in src
