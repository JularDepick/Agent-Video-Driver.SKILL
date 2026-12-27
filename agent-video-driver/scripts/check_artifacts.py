# -*- coding: utf-8 -*-
"""
阶段产物齐套校验: 核对一个视频工程的必交产物是否落盘, 并扫确认单与简报里的悬空文件引用

  python scripts/check_artifacts.py <工程目录>
  python scripts/check_artifacts.py <工程目录> --json <报告路径>

校验口径:
  必交产物缺失, 或单据引用的文件在工程内不存在, 退出 1; 用法错误退出 2; 齐全退出 0.
  交付阶段留证项 (成片, PSNR 复测记录, 分镜拼板) 缺失只告警, 不判失败.

必交产物对应 workflow.md 各阶段:
  阶段 1  prompts/brief.md, prompts/requirements.md, prompts/coverage.md
  阶段 2  script.md
  阶段 3  prompts/treatment.md, prompts/style-and-score.md, STYLE.md 牌面与
          STYLE_candidates.md 候选记录双留痕, 候选样图与试听片段 (单据登记路径)
  阶段 4  audio/score.wav, temp/score_env.npz, temp/qa/audio_bars.md
  阶段 5  开头 10 秒带音轨样片 temp/preview*.mp4
  贯穿   theme.py, scene_module.py, credits.md
  whatif  免责第三处: credits.md 末段"发布文案"小节 (或 release.md) 落免责句式

缺失与未登记的区分:
  确认单中已登记的样图, 试听, 拼板路径不存在按悬空引用判失败; 分镜表混排命令模板
  与计划路径, 其内悬空引用只告警; 单据未登记某类留证项不反推必交, 只对未登记的
  拼板 glob 给告警. whatif 发布文案为预设强制项, 缺件判失败.

退出码: 0 齐套; 1 有缺失或悬空引用; 2 用法错误 (工程目录不存在或不可读).
"""
import argparse
import glob
import json
import os
import re
import sys

for _stream in (sys.stdout, sys.stderr):
    try:
        _stream.reconfigure(errors="replace")
    except (AttributeError, ValueError):
        pass

# 必交单文件: (标签, 相对路径)
REQUIRED_FILES = [
    ("简报", "prompts/brief.md"),
    ("立项单", "prompts/requirements.md"),
    ("覆盖度与结构单", "prompts/coverage.md"),
    ("风格与配乐单", "prompts/style-and-score.md"),
    ("TREATMENT 三候选结构", "prompts/treatment.md"),
    ("屏文案表", "script.md"),
    ("分镜表", "storyboard.md"),
    ("配置源 theme.py", "theme.py"),
    ("场景模块 scene_module.py", "scene_module.py"),
    ("素材署名 credits.md", "credits.md"),
    ("音频包络 score_env.npz", "temp/score_env.npz"),
    ("风格牌面 STYLE.md", "STYLE.md"),
    ("候选记录 STYLE_candidates.md", "STYLE_candidates.md"),
]

# 必交多选一: (标签, [候选相对路径])
REQUIRED_ONE_OF = [
    ("配乐 WAV", ["audio/score.wav", "audio/score_mix.wav", "audio/mix.wav"]),
    ("逐小节表 audio_bars.md", ["temp/qa/audio_bars.md", "temp/env_bars.md"]),
]

# 交付阶段留证项, 缺失只告警: (标签, [候选相对路径])
WARNING_ONE_OF = [
    ("PSNR 复测记录 psnr.json", ["temp/qa/psnr.json", "temp/psnr.json"]),
]

# 必交通配: (标签, [glob 模式, 相对工程目录])
REQUIRED_GLOBS = [
    ("开头 10 秒带音轨样片", ["temp/preview*.mp4", "temp/*intro*.mp4"]),
]

# 留证通配, 只告警: (标签, [glob 模式])
WARNING_GLOBS = [
    ("交付成片", ["out/*.mp4"]),
    ("分镜故事板拼板", ["temp/qa/sheet-*.jpg", "temp/qa/sheet-*.png",
                        "temp/storyboard_sheet*.png", "temp/storyboard_sheet*.jpg"]),
]

# 悬空引用扫确认单与分镜表; brief.md 是滚动规划笔记, 里面的路径是计划值, 不核对
SCAN_FILES = ("requirements.md", "coverage.md", "style-and-score.md", "storyboard.md")
PATH_RE = re.compile(r"(?:prompts|temp|audio|out|scripts)/[A-Za-z0-9_./-]+")
# 模板示例占位值, 不是真实交付物
PLACEHOLDER_NAMES = {"用户文件", "成片.mp4", "用户文件路径"}
# 可选轨道: 只有做拟音时才落 sfx.wav, 缺失不判失败
OPTIONAL_NAMES = {"sfx.wav"}
# 引用 token 里出现这些字符视为占位或模式, 不做存在性核对
SKIP_CHARS = set("<>*?:#")
# 未被采用的候选行标记; 该行的音频试听片段引用记告警, 样图引用仍按悬空核对
UNADOPTED_MARKS = ("否", "未采用")
# whatif 预设 id 与免责第三处发布文案的校验口径
WHATIF_PRESET_ID = "whatif"
RELEASE_SECTION = "发布文案"
RELEASE_FRAGMENTS = ("虚构", "示意")


def _exists(root, rel):
    return os.path.exists(os.path.join(root, rel))


def _check_one_of(root, pairs):
    """返回 (缺失清单, 告警清单); 每项为 (标签, 已落空的候选路径列表)"""
    missing, warnings = [], []
    for label, candidates in pairs:
        hits = [p for p in candidates if _exists(root, p)]
        if not hits:
            missing.append((label, list(candidates)))
    return missing, warnings


def _check_globs(root, groups):
    """通配组: 任一模式命中即通过; 返回未通过的 (标签, 模式列表)"""
    failed = []
    for label, patterns in groups:
        hits = []
        for pat in patterns:
            hits.extend(glob.glob(os.path.join(root, pat)))
        if not hits:
            failed.append((label, list(patterns)))
    return failed


def _iter_scan_files(root):
    """收集单据扫描文件: prompts/ 下三张确认单, 另加工程根的分镜表"""
    d = os.path.join(root, "prompts")
    files = [os.path.join(d, n) for n in sorted(os.listdir(d))
             if n in SCAN_FILES] if os.path.isdir(d) else []
    storyboard = os.path.join(root, "storyboard.md")
    if os.path.isfile(storyboard):
        files.append(storyboard)
    return files


def _read_text(path):
    try:
        return open(path, encoding="utf-8").read()
    except OSError:
        return ""


def _project_preset_id(root):
    """读工程 PRESET.md/preset.md 的 frontmatter id; 读不到返回 None"""
    for name in ("PRESET.md", "preset.md"):
        text = _read_text(os.path.join(root, name))
        if not text:
            continue
        for line in text.splitlines():
            line = line.strip()
            if line == "---":
                continue
            key, _, val = line.partition(":")
            if key.strip() == "id":
                return val.strip().strip("\"'")
    return None


def _section_body(text, heading):
    """取某标题小节的正文, 到下一个标题行为止"""
    body, capture = [], False
    for line in text.splitlines():
        if line.strip().startswith("#"):
            if capture:
                break
            capture = line.strip().lstrip("#").strip() == heading
            continue
        if capture:
            body.append(line)
    return "\n".join(body)


def _release_copy_ok(root):
    """whatif 免责第三处: credits.md 发布文案小节或 release.md 含免责句式关键片段"""
    release = _read_text(os.path.join(root, "release.md"))
    if release and all(f in release for f in RELEASE_FRAGMENTS):
        return True
    section = _section_body(_read_text(os.path.join(root, "credits.md")), RELEASE_SECTION)
    return bool(section) and all(f in section for f in RELEASE_FRAGMENTS)


def _extract_refs(text):
    """从一张确认单文本里抽出工程相对路径引用, 剔除模板示例与占位值

    返回 [(ref, unadopted)]; unadopted 表示该引用落在未被采用的候选行
    """
    refs = []
    for line in text.splitlines():
        is_example = "例 " in line or "例`" in line or "<" in line
        unadopted = any(mark in line for mark in UNADOPTED_MARKS)
        for m in PATH_RE.finditer(line):
            tok = m.group(0).rstrip(".,);，。、")
            if tok.endswith("/"):
                continue
            # 通配符与尖括号占位被正则字符类截断, 回看命中点尾字符
            tail = line[m.end():m.end() + 1]
            if any(c in tok for c in SKIP_CHARS) or tail in SKIP_CHARS:
                continue
            base = os.path.basename(tok)
            if base in PLACEHOLDER_NAMES or base in OPTIONAL_NAMES:
                continue
            if tok.startswith("temp/frames_") or "skill-eval" in tok:
                continue
            if is_example:
                continue
            refs.append((tok, unadopted))
    # 去重保序
    seen, out = set(), []
    for tok, unadopted in refs:
        if tok not in seen:
            seen.add(tok)
            out.append((tok, unadopted))
    return out


def scan_dangling(root):
    """扫确认单引用; 返回 (悬空失败清单, 悬空告警清单)

    失败: 已采纳行或正文引用的文件在工程内不存在; 告警: 未采用候选行的引用不存在
    """
    dangling, dangling_warn = [], []
    scripts_copy = os.path.isdir(os.path.join(root, "scripts"))
    for path in _iter_scan_files(root):
        try:
            text = open(path, encoding="utf-8").read()
        except (UnicodeDecodeError, OSError):
            continue
        rel_file = os.path.relpath(path, root).replace(os.sep, "/")
        for ref, unadopted in _extract_refs(text):
            if ref.startswith("scripts/") and not scripts_copy:
                continue
            if not _exists(root, ref):
                item = {"file": rel_file, "ref": ref}
                # 分镜表混排命令模板与计划路径, 悬空只告警; 成片留证交付阶段才存在;
                # 未采用候选的非样图引用; 均只告警
                if (rel_file == "storyboard.md" or ref.startswith("out/")
                        or (unadopted and not ref.endswith(".png"))):
                    dangling_warn.append(item)
                else:
                    dangling.append(item)
    return dangling, dangling_warn


def audit(root, allow_missing_candidates=False):
    """跑全部校验, 返回结果 dict"""
    missing, warnings = [], []

    for label, rel in REQUIRED_FILES:
        if _exists(root, rel):
            continue
        # 旧工程兼容: 显式放行候选记录缺件, 降为告警而非失败
        if allow_missing_candidates and rel == "STYLE_candidates.md":
            warnings.append({"label": label, "paths": [rel]})
        else:
            missing.append({"label": label, "paths": [rel]})

    m, _ = _check_one_of(root, REQUIRED_ONE_OF)
    missing += [{"label": l, "paths": ps} for l, ps in m]

    w, _ = _check_one_of(root, WARNING_ONE_OF)
    warnings += [{"label": l, "paths": ps} for l, ps in w]

    missing += [{"label": l, "paths": ps} for l, ps in _check_globs(root, REQUIRED_GLOBS)]
    warnings += [{"label": l, "paths": ps} for l, ps in _check_globs(root, WARNING_GLOBS)]

    dangling, dangling_warn = scan_dangling(root)
    for item in dangling_warn:
        warnings.append({"label": "未采用候选的悬空引用", "paths": [item["ref"]],
                         "file": item["file"]})

    if _project_preset_id(root) == WHATIF_PRESET_ID and not _release_copy_ok(root):
        missing.append({"label": "whatif 发布文案 (免责第三处)",
                        "paths": ["credits.md#发布文案", "release.md"]})

    ok = not missing and not dangling
    return {
        "project": os.path.abspath(root),
        "ok": ok,
        "missing": missing,
        "dangling": dangling,
        "warnings": warnings,
    }


def _print_report(report):
    if report["missing"]:
        print("必交产物缺失:")
        for item in report["missing"]:
            print("  [miss] %s: %s" % (item["label"], ", ".join(item["paths"])))
    if report["dangling"]:
        print("单据悬空引用:")
        for item in report["dangling"]:
            print("  [miss] %s -> %s" % (item["file"], item["ref"]))
    if report["warnings"]:
        print("留证项缺失 (告警, 不拦工):")
        for item in report["warnings"]:
            loc = item.get("file")
            tail = (" (%s)" % loc) if loc else ""
            print("  [warn] %s: %s%s" % (item["label"], ", ".join(item["paths"]), tail))
    if report["ok"]:
        print("[ok] 必交产物齐全, 无悬空引用")
    else:
        print("[fail] 有必交产物缺失或悬空引用, 见上面清单")


def main(argv=None):
    ap = argparse.ArgumentParser(
        description="核对视频工程必交产物与单据悬空引用, 退出码 0 齐套 / 1 缺失或悬空 / 2 用法错误")
    ap.add_argument("project", help="工程目录 (含 prompts/, script.md, storyboard.md 等)")
    ap.add_argument("--json", dest="json_path", default=None,
                    help="把校验报告写成 JSON 到指定路径")
    ap.add_argument("--allow-missing-candidates", action="store_true",
                    help="旧工程兼容: 缺 STYLE_candidates.md 降为告警, 不判失败")
    a = ap.parse_args(argv)

    root = a.project
    if not os.path.isdir(root):
        print("工程目录不存在或不是目录: %s" % root)
        return 2

    report = audit(root, allow_missing_candidates=a.allow_missing_candidates)
    _print_report(report)

    if a.json_path:
        parent = os.path.dirname(os.path.abspath(a.json_path))
        if parent:
            os.makedirs(parent, exist_ok=True)
        with open(a.json_path, "w", encoding="utf-8", newline="\n") as f:
            json.dump(report, f, ensure_ascii=False, indent=2)

    return 0 if report["ok"] else 1


if __name__ == "__main__":
    sys.exit(main())
