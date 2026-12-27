# -*- coding: utf-8 -*-
"""check_artifacts.py 回归: 必交产物存在性, 悬空引用, 退出码 0/1/2 与真实样本复跑

构造临时工程目录覆盖正向 (齐套退出 0) 与负向 (缺 treatment, 缺 audio_bars,
单据悬空样图, 缺开头样片, 未采用行告警不拦工, 用法错误退出 2);
真实评测工程只读复跑, 缺目录时跳过.
"""
import json
import os
import subprocess
import sys

import pytest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SCRIPT = os.path.join(ROOT, "agent-video-driver", "scripts", "check_artifacts.py")
# 真实评测工程是只读样本, 可能不在本机; 候选路径逐一探测
_EVAL_CANDIDATES = [
    os.environ.get("SKILL_EVAL_ROOT", ""),
    os.path.join(ROOT, "temp", "skill-eval-20261227"),
]
EVAL_ROOT = next((p for p in _EVAL_CANDIDATES if p and os.path.isdir(p)), None)

# 齐套工程的骨架文件: 相对路径 -> 内容
SKELETON = {
    "prompts/brief.md": "# 简报",
    "prompts/requirements.md": "# 立项单",
    "prompts/coverage.md": "# 覆盖度与结构单",
    "prompts/style-and-score.md": "# 风格与配乐单",
    "prompts/treatment.md": "# TREATMENT",
    "script.md": "# 屏文案表",
    "storyboard.md": "# 分镜表",
    "theme.py": "# 配置源",
    "scene_module.py": "# 场景模块",
    "credits.md": "# 素材署名",
    "audio/score.wav": "pcm",
    "temp/score_env.npz": "env",
    "temp/qa/audio_bars.md": "# 逐小节表",
    "STYLE.md": "# 风格牌面",
    "STYLE_candidates.md": "# 候选记录",
    "temp/preview_intro.mp4": "mp4",
    "temp/qa/psnr.json": "{}",
}

WHATIF_PRESET_MD = (
    "---\n"
    "id: whatif\n"
    "name: 假如xxxx (架空地图推演)\n"
    "---\n"
)
RELEASE_SECTION = (
    "## 发布文案\n\n"
    "本片为架空世界题材地图动画. 片中事件均为虚构, 地图旗帜标记仅作剧情示意, "
    "不作为现实疆界或军事部署的依据.\n"
)


def _make_project(tmp_path, files=None, style_sheet=""):
    """落一个齐套工程; files 覆盖或追加骨架; style_sheet 替换风格与配乐单内容"""
    root = tmp_path / "proj"
    for d in ("prompts", "temp/qa", "audio/bgm", "out", "scripts"):
        (root / d).mkdir(parents=True, exist_ok=True)
    content = dict(SKELETON)
    if files:
        content.update(files)
    for rel, text in content.items():
        p = root / rel
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_text(text, encoding="utf-8")
    if style_sheet:
        (root / "prompts" / "style-and-score.md").write_text(style_sheet, encoding="utf-8")
    return root


def _run(root, json_path=None, extra=None):
    cmd = [sys.executable, SCRIPT, str(root)]
    if json_path:
        cmd += ["--json", str(json_path)]
    if extra:
        cmd += extra
    return subprocess.run(cmd, capture_output=True, text=True,
                         encoding="utf-8", errors="replace")


def _write_preset(root, preset_id="whatif"):
    (root / "PRESET.md").write_text(WHATIF_PRESET_MD, encoding="utf-8")


def _load_report(tmp_path, name="report.json"):
    with open(tmp_path / name, encoding="utf-8") as f:
        return json.load(f)


def test_complete_project_passes(tmp_path):
    root = _make_project(tmp_path)
    res = _run(root, tmp_path / "report.json")
    assert res.returncode == 0, res.stdout + res.stderr
    report = _load_report(tmp_path)
    assert report["ok"] is True
    assert report["missing"] == []
    assert report["dangling"] == []


def test_missing_treatment_exit_one(tmp_path):
    root = _make_project(tmp_path)
    (root / "prompts" / "treatment.md").unlink()
    res = _run(root, tmp_path / "report.json")
    assert res.returncode == 1, res.stdout + res.stderr
    report = _load_report(tmp_path)
    labels = [item["label"] for item in report["missing"]]
    assert any("TREATMENT" in label for label in labels)


def test_missing_audio_bars_exit_one(tmp_path):
    root = _make_project(tmp_path)
    (root / "temp" / "qa" / "audio_bars.md").unlink()
    res = _run(root, tmp_path / "report.json")
    assert res.returncode == 1, res.stdout + res.stderr
    report = _load_report(tmp_path)
    assert any("audio_bars" in item["label"] for item in report["missing"])


def test_missing_style_candidates_exit_one(tmp_path):
    root = _make_project(tmp_path)
    (root / "STYLE_candidates.md").unlink()
    res = _run(root, tmp_path / "report.json")
    assert res.returncode == 1, res.stdout + res.stderr
    report = _load_report(tmp_path)
    labels = [item["label"] for item in report["missing"]]
    assert any("候选记录" in label for label in labels)


def test_missing_style_candidates_allowed_flag_warns(tmp_path):
    root = _make_project(tmp_path)
    (root / "STYLE_candidates.md").unlink()
    res = _run(root, tmp_path / "report.json", extra=["--allow-missing-candidates"])
    assert res.returncode == 0, res.stdout + res.stderr
    report = _load_report(tmp_path)
    assert report["missing"] == []
    assert any("候选记录" in item["label"] for item in report["warnings"])


def test_whatif_release_copy_in_credits_passes(tmp_path):
    root = _make_project(tmp_path)
    _write_preset(root)
    (root / "credits.md").write_text("# 素材署名\n\n" + RELEASE_SECTION, encoding="utf-8")
    res = _run(root, tmp_path / "report.json")
    assert res.returncode == 0, res.stdout + res.stderr
    report = _load_report(tmp_path)
    assert report["missing"] == []


def test_whatif_release_copy_missing_fails(tmp_path):
    root = _make_project(tmp_path)
    _write_preset(root)
    res = _run(root, tmp_path / "report.json")
    assert res.returncode == 1, res.stdout + res.stderr
    report = _load_report(tmp_path)
    labels = [item["label"] for item in report["missing"]]
    assert any("发布文案" in label for label in labels)


def test_whatif_release_copy_release_md_passes(tmp_path):
    root = _make_project(tmp_path)
    _write_preset(root)
    (root / "release.md").write_text(RELEASE_SECTION, encoding="utf-8")
    res = _run(root, tmp_path / "report.json")
    assert res.returncode == 0, res.stdout + res.stderr
    report = _load_report(tmp_path)
    assert report["missing"] == []


def test_dangling_sample_image_exit_one(tmp_path):
    sheet = (
        "| A | 深蓝 | 底色 | 强调 | `temp/style_A.png` | 选定 |\n"
        "| B | 纸黄 | 纸底 | 砖红 | `temp/style_B.png` | 否 |\n"
    )
    root = _make_project(tmp_path, style_sheet=sheet)
    # style_A.png 也没落盘, 已采纳行悬空必须拦
    res = _run(root, tmp_path / "report.json")
    assert res.returncode == 1, res.stdout + res.stderr
    report = _load_report(tmp_path)
    refs = [item["ref"] for item in report["dangling"]]
    assert "temp/style_A.png" in refs
    assert "temp/style_B.png" in refs


def test_missing_preview_mp4_exit_one(tmp_path):
    root = _make_project(tmp_path)
    (root / "temp" / "preview_intro.mp4").unlink()
    res = _run(root, tmp_path / "report.json")
    assert res.returncode == 1, res.stdout + res.stderr
    report = _load_report(tmp_path)
    assert any("样片" in item["label"] for item in report["missing"])


def test_unadopted_row_missing_audio_is_warning_only(tmp_path):
    sheet = (
        "| A | 自带 BGM | 使用模板音频 | `audio/bgm/we-never.mp3` | 选定 |\n"
        "| C | 程序化 | 仅用户要求时启用 | `temp/score_C.wav` | 否 |\n"
    )
    bgm = tmp_path / "proj" / "audio" / "bgm" / "we-never.mp3"
    root = _make_project(tmp_path, style_sheet=sheet)
    bgm.write_text("mp3", encoding="utf-8")
    res = _run(root, tmp_path / "report.json")
    assert res.returncode == 0, res.stdout + res.stderr
    report = _load_report(tmp_path)
    assert report["dangling"] == []
    assert any("score_C.wav" in item["paths"][0] for item in report["warnings"])


def test_usage_error_on_missing_dir(tmp_path):
    res = _run(tmp_path / "no-such-dir")
    assert res.returncode == 2, res.stdout + res.stderr


def test_usage_error_on_missing_arg():
    res = subprocess.run([sys.executable, SCRIPT], capture_output=True,
                         text=True, encoding="utf-8", errors="replace")
    assert res.returncode == 2


EVAL_PROJECTS = ("vke-nobel", "whatif-babies", "deepseek-harness", "network-protocols")


@pytest.mark.skipif(EVAL_ROOT is None, reason="评测工程目录不在本机")
@pytest.mark.parametrize("name", EVAL_PROJECTS)
def test_real_eval_projects_run(name):
    """真实评测工程只读复跑: 脚本可执行, 报告结构完整, 退出码只取 0 或 1"""
    project = os.path.join(EVAL_ROOT, name, "project")
    assert os.path.isdir(project), project
    res = _run(project)
    assert res.returncode in (0, 1), res.stdout + res.stderr
    assert "ok" in res.stdout or "fail" in res.stdout
