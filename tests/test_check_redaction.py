# -*- coding: utf-8 -*-
"""check_redaction.py 去敏反查回归测试: 词表反查, 未覆盖口径, 无源素材 N/A 路线."""
import json
import os
import subprocess
import sys
import zipfile

import pytest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SCRIPTS = os.path.join(ROOT, "agent-video-driver", "scripts")
CHECK_REDACTION = os.path.join(SCRIPTS, "check_redaction.py")


def _run(*args):
    cmd = [sys.executable, CHECK_REDACTION] + list(args)
    return subprocess.run(cmd, capture_output=True, text=True,
                          encoding="utf-8", errors="replace")


def _write_text(dir_path, name, content):
    path = os.path.join(str(dir_path), name)
    with open(path, "w", encoding="utf-8") as f:
        f.write(content)
    return path


def _write_bytes(dir_path, name, raw):
    path = os.path.join(str(dir_path), name)
    with open(path, "wb") as f:
        f.write(raw)
    return path


def _wav_raw(text):
    info = b"INFO" + b"IART" + (len(text) + 1).to_bytes(2, "little") \
        + text.encode("utf-8") + b"\x00"
    chunk = b"LIST" + len(info).to_bytes(4, "little") + info
    return b"RIFF" + (len(chunk) + 4).to_bytes(4, "little") + b"WAVE" + chunk


def _jpg_raw(comment):
    body = comment.encode("utf-8")
    return b"\xff\xd8\xff\xfe" + (len(body) + 2).to_bytes(2, "big") + body + b"\xff\xd9"


def _write_meta_docx(path, creator, company):
    core = ('<?xml version="1.0" encoding="UTF-8" standalone="yes"?>\n'
            '<cp:coreProperties xmlns:cp="http://schemas.openxmlformats.org/'
            'package/2006/metadata/core-properties" '
            'xmlns:dc="http://purl.org/dc/elements/1.1/">'
            "<dc:creator>%s</dc:creator>"
            "<cp:lastModifiedBy>%s</cp:lastModifiedBy></cp:coreProperties>"
            % (creator, creator))
    app = ('<?xml version="1.0" encoding="UTF-8" standalone="yes"?>\n'
           '<Properties xmlns="http://schemas.openxmlformats.org/officeDocument/'
           '2006/extended-properties"><Company>%s</Company></Properties>' % company)
    with zipfile.ZipFile(path, "w") as z:
        z.writestr("docProps/core.xml", core)
        z.writestr("docProps/app.xml", app)
        z.writestr("word/document.xml", "<w:document/>")


def _dirs(tmp_path):
    src = tmp_path / "src"
    out = tmp_path / "out"
    src.mkdir()
    out.mkdir()
    return str(src), str(out)


def test_words_json_clean_pass(tmp_path):
    src, out = _dirs(tmp_path)
    words = os.path.join(src, "words.json")
    open(words, "w", encoding="utf-8").write(json.dumps(["ForbiddenMarkXyz"]))
    _write_text(out, "note.md", "# 交付\n本片全代码生成.\n")
    res = _run("--words", words, "--scan", out)
    assert res.returncode == 0, res.stdout + res.stderr


def test_words_json_hit_fail(tmp_path):
    src, out = _dirs(tmp_path)
    words = os.path.join(src, "words.json")
    open(words, "w", encoding="utf-8").write(json.dumps(["ForbiddenMarkXyz"]))
    _write_text(out, "note.md", "# 交付\n引用 ForbiddenMarkXyz 字样.\n")
    res = _run("--words", words, "--scan", out)
    assert res.returncode == 1, res.stdout + res.stderr
    assert "命中" in res.stdout


def test_meta_derived_clean_pass(tmp_path):
    src, out = _dirs(tmp_path)
    meta = os.path.join(src, "meta.docx")
    _write_meta_docx(meta, "Jane Doe", "Acme Labs")
    _write_text(out, "note.md", "# 交付\n无归属信息.\n")
    res = _run("--meta", meta, "--scan", out)
    assert res.returncode == 0, res.stdout + res.stderr


def test_meta_derived_hit_fail(tmp_path):
    src, out = _dirs(tmp_path)
    meta = os.path.join(src, "meta.docx")
    _write_meta_docx(meta, "Jane Doe", "Acme Labs")
    _write_text(out, "note.md", "# 交付\n作者 Jane Doe 来自 Acme Labs.\n")
    res = _run("--meta", meta, "--scan", out)
    assert res.returncode == 1, res.stdout + res.stderr
    assert "命中" in res.stdout
    # 命中记录只写形态与位置, 不回显原文
    assert "Jane Doe" not in res.stdout
    assert "Acme Labs" not in res.stdout


def test_missing_scan_is_usage_error(tmp_path):
    res = _run("--meta", str(tmp_path / "none.docx"), "--scan",
               str(tmp_path / "no-such-dir"))
    assert res.returncode == 2, res.stdout + res.stderr


def test_uncovered_file_exit_3(tmp_path):
    src, out = _dirs(tmp_path)
    words = os.path.join(src, "words.json")
    open(words, "w", encoding="utf-8").write(json.dumps(["x"]))
    _write_text(out, "payload.bin", "not a recognized type")
    res = _run("--words", words, "--scan", out)
    assert res.returncode == 3, res.stdout + res.stderr
    assert "未覆盖" in res.stdout


def test_uncovered_file_allow_uncovered_pass(tmp_path):
    src, out = _dirs(tmp_path)
    words = os.path.join(src, "words.json")
    open(words, "w", encoding="utf-8").write(json.dumps(["x"]))
    _write_text(out, "payload.bin", "not a recognized type")
    res = _run("--words", words, "--scan", out, "--allow-uncovered")
    assert res.returncode == 0, res.stdout + res.stderr


def test_active_route_npz_uncovered_exit_3(tmp_path):
    src, out = _dirs(tmp_path)
    words = os.path.join(src, "words.json")
    open(words, "w", encoding="utf-8").write(json.dumps(["x"]))
    _write_bytes(out, "env.npz", b"npz")
    res = _run("--words", words, "--scan", out)
    assert res.returncode == 3, res.stdout + res.stderr
    assert "未覆盖" in res.stdout


def test_active_route_jpg_comment_hit_fail(tmp_path):
    src, out = _dirs(tmp_path)
    words = os.path.join(src, "words.json")
    open(words, "w", encoding="utf-8").write(json.dumps(["ForbiddenMarkXyz"]))
    _write_bytes(out, "photo.jpg", _jpg_raw("note ForbiddenMarkXyz"))
    res = _run("--words", words, "--scan", out)
    assert res.returncode == 1, res.stdout + res.stderr
    assert "命中" in res.stdout
    assert "ForbiddenMarkXyz" not in res.stdout


def test_no_source_clean_pass(tmp_path):
    _, out = _dirs(tmp_path)
    _write_text(out, "note.md", "# 交付\n本片全代码生成, 不引入外部素材.\n")
    res = _run("--no-source", "--scan", out)
    assert res.returncode == 0, res.stdout + res.stderr
    assert "去敏 N/A" in res.stdout


def test_no_source_code_generated_media_not_uncovered(tmp_path):
    _, out = _dirs(tmp_path)
    _write_text(out, "note.md", "# 交付\n全代码生成.\n")
    _write_bytes(out, "score.wav", _wav_raw("plain"))
    _write_bytes(out, "bgm.mp3", b"mp3data")
    _write_bytes(out, "env.npz", b"npz")
    _write_bytes(out, "sheet.jpg", _jpg_raw("plain"))
    res = _run("--no-source", "--scan", out)
    assert res.returncode == 0, res.stdout + res.stderr


def test_no_source_wav_meta_residual_fail(tmp_path):
    _, out = _dirs(tmp_path)
    _write_bytes(out, "score.wav", _wav_raw("contact zhangsan@example.com"))
    res = _run("--no-source", "--scan", out)
    assert res.returncode == 1, res.stdout + res.stderr
    assert "邮箱" in res.stdout


def test_no_source_dirty_fail(tmp_path):
    _, out = _dirs(tmp_path)
    _write_text(out, "note.md",
                "# 工作记录\n联系人 13812345678\n邮箱 zhangsan@example.com\n")
    res = _run("--no-source", "--scan", out)
    assert res.returncode == 1, res.stdout + res.stderr
    assert "邮箱" in res.stdout
    assert "含数字" in res.stdout


def test_no_source_conflict_with_words_is_usage_error(tmp_path):
    src, out = _dirs(tmp_path)
    words = os.path.join(src, "words.json")
    open(words, "w", encoding="utf-8").write(json.dumps(["x"]))
    res = _run("--no-source", "--words", words, "--scan", out)
    assert res.returncode == 2, res.stdout + res.stderr


def test_no_source_report_marked_na(tmp_path):
    _, out = _dirs(tmp_path)
    _write_text(out, "note.md", "# 交付\n全代码生成.\n")
    report = str(tmp_path / "redaction.md")
    res = _run("--no-source", "--scan", out, "--report", report)
    assert res.returncode == 0, res.stdout + res.stderr
    text = open(report, encoding="utf-8").read()
    assert "去敏 N/A" in text
