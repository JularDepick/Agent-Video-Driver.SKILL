# -*- coding: utf-8 -*-
"""qa / check_black / check_audio 审核口径修复的回归测试.

用临时合成图与最小 WAV (或打桩量测) 构造用例, 不依赖真实样片路径.
覆盖: 真空场仍硬失败, 深色稀疏亮字默认进待复核, --strict-dark 恢复硬失败,
未传 --bg 告警且 JSON 标 not-run, pix_th 参数生效, check_audio stem/final 口径.
"""
import json
import os
import struct
import sys
import wave

import pytest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SCRIPTS = os.path.join(ROOT, "agent-video-driver", "scripts")
if SCRIPTS not in sys.path:
    sys.path.insert(0, SCRIPTS)

import qa  # noqa: E402
import check_black  # noqa: E402
import check_audio  # noqa: E402


def _write_plan(path, duration=2.0, fps=30.0):
    plan = {"fps": fps, "duration": duration, "scenes": [
        {"title": "s", "screens": [{"n": 1, "t": 0.0, "dur": duration}]}]}
    with open(path, "w", encoding="utf-8") as f:
        json.dump(plan, f)


def _make_frame(frames_dir, block=None, size=(160, 90), lo=(10, 12, 18), hi=(30, 32, 40)):
    """写一屏多色渐变帧, 避开纯色导致的低色数空场误判; block 为 (x, y, w, h, rgb)"""
    from PIL import Image
    os.makedirs(frames_dir, exist_ok=True)
    w, h = size
    img = Image.new("RGB", size)
    for y in range(h):
        for x in range(w):
            fx, fy = x / float(w), y / float(h)
            mix = (fx, fy, (fx + fy) / 2.0)
            rgb = tuple(int(lo[c] + (hi[c] - lo[c]) * mix[c]) for c in range(3))
            img.putpixel((x, y), rgb)
    if block is not None:
        x, y, bw, bh, rgb = block
        for by in range(y, min(y + bh, h)):
            for bx in range(x, min(x + bw, w)):
                img.putpixel((bx, by), rgb)
    for i in range(61):
        img.save(os.path.join(frames_dir, qa.FRAME_PATTERN % i))


def _run_qa(frames_dir, plan, out, *extra):
    return qa.main([frames_dir, "--plan", plan, "--out", out] + list(extra))


def test_dark_verdict_rescues_sparse_bright_peak():
    """稀疏构图下亮部峰值达标即不判偏暗; 双低且无亮部峰值才判偏暗."""
    dark, _ = qa.dark_verdict(70.0, 110.0, bright=0.004, peak=180.0)
    assert dark is False
    dark, note = qa.dark_verdict(70.0, 110.0, bright=0.0, peak=None)
    assert dark is True
    assert "偏暗" in note
    ok, _ = qa.dark_verdict(70.0, 180.0, bright=0.01, peak=None)
    assert ok is False


def test_qa_blank_still_hard_fails(tmp_path):
    """负向对照: 真空白屏仍硬失败退出 1, 不因偏暗分档而放松."""
    from PIL import Image
    frames = tmp_path / "frames"
    plan = tmp_path / "plan.json"
    out = tmp_path / "qa"
    _write_plan(str(plan))
    os.makedirs(str(frames), exist_ok=True)
    img = Image.new("RGB", (160, 90), (0, 0, 0))
    for i in range(61):
        img.save(os.path.join(str(frames), qa.FRAME_PATTERN % i))
    code = _run_qa(str(frames), str(plan), str(out))
    assert code == 1


def test_qa_dark_sparse_default_review_strict_fails(tmp_path):
    """深色底稀疏暗字默认只进待复核 (退出 0); --strict-dark 恢复硬失败 (退出 1)."""
    frames = tmp_path / "frames"
    plan = tmp_path / "plan.json"
    out = tmp_path / "qa"
    _write_plan(str(plan))
    # 暗蓝渐变底加一小块暗灰块: 无 luma>140 亮部, p95/p99 双低, 落偏暗待复核
    _make_frame(str(frames), block=(4, 4, 10, 10, (120, 120, 130)))

    code = _run_qa(str(frames), str(plan), str(out))
    assert code == 0
    strict = _run_qa(str(frames), str(plan), str(out), "--strict-dark")
    assert strict == 1


def test_qa_bg_not_run_warns_and_marks_json(tmp_path, capsys):
    """未传 --bg: 打印告警, 汇总 JSON 标 bg_diff 状态 not-run, 不再静默跳过."""
    frames = tmp_path / "frames"
    plan = tmp_path / "plan.json"
    out = tmp_path / "qa"
    js = tmp_path / "summary.json"
    _write_plan(str(plan))
    _make_frame(str(frames), block=(4, 4, 60, 30, (210, 210, 220)),
                lo=(30, 34, 44), hi=(90, 92, 100))

    code = _run_qa(str(frames), str(plan), str(out), "--json", str(js))
    assert code == 0
    captured = capsys.readouterr()
    assert "纯背景差分未执行" in captured.out
    with open(js, encoding="utf-8") as f:
        summary = json.load(f)
    assert summary["bg_diff"]["status"] == "not-run"
    assert summary["bg_diff"]["rows"] == []


def test_check_black_pix_th_parameter():
    """pix_th 可由参数覆盖, 滤镜串带出对应阈值; 缺省保持历史 0.10."""
    assert "pix_th=0.10" in check_black.blackdetect_vf(check_black.DEFAULT_PIX_TH)
    assert "pix_th=0.15" in check_black.blackdetect_vf(0.15)


def _write_min_wav(path):
    n = 48000
    frames = b"".join(struct.pack("<hh", 0, 0) for _ in range(n))
    with wave.open(str(path), "wb") as w:
        w.setnchannels(2)
        w.setsampwidth(2)
        w.setframerate(n)
        w.writeframes(frames)


def test_check_audio_final_out_of_range_fails(monkeypatch, tmp_path):
    """final 档响度/真峰出界判不合格退出 1."""
    wav = tmp_path / "score.wav"
    _write_min_wav(wav)
    monkeypatch.setattr(check_audio, "probe",
                        lambda p: ({"codec": "pcm", "channels": 2,
                                    "sample_rate": 48000, "duration": 1.0}, None))
    monkeypatch.setattr(check_audio, "ebur128",
                        lambda p, a, b: ({"lufs": -10.0, "lra": 6.0,
                                          "true_peak": 0.5}, None))
    monkeypatch.setattr(check_audio, "decode_levels",
                        lambda p, a, b: ({"samples": 100, "peak": 0.5,
                                          "peak_dbfs": -6.0, "clipped": 0}, None))
    assert check_audio.main([str(wav)]) == 1


def test_check_audio_stem_out_of_range_pending(monkeypatch, tmp_path, capsys):
    """stem 档响度/真峰出界只记待闭环提示, 退出 0; 削波仍硬失败退出 1."""
    wav = tmp_path / "score.wav"
    _write_min_wav(wav)
    monkeypatch.setattr(check_audio, "probe",
                        lambda p: ({"codec": "pcm", "channels": 2,
                                    "sample_rate": 48000, "duration": 1.0}, None))
    monkeypatch.setattr(check_audio, "ebur128",
                        lambda p, a, b: ({"lufs": -10.0, "lra": 6.0,
                                          "true_peak": 0.5}, None))
    monkeypatch.setattr(check_audio, "decode_levels",
                        lambda p, a, b: ({"samples": 100, "peak": 0.5,
                                          "peak_dbfs": -6.0, "clipped": 0}, None))
    assert check_audio.main([str(wav), "--stage", "stem"]) == 0
    out = capsys.readouterr().out
    assert "[待闭环]" in out
    assert "混音前 stem" in out

    monkeypatch.setattr(check_audio, "decode_levels",
                        lambda p, a, b: ({"samples": 100, "peak": 1.0,
                                          "peak_dbfs": -0.0, "clipped": 5}, None))
    assert check_audio.main([str(wav), "--stage", "stem"]) == 1
