# -*- coding: utf-8 -*-
"""
预设层的发现, 展示与校验

通用层不绑定任何体裁与风格; 具体视频模板放在 templates/<id>/ 下,
每个预设用一份 preset.md 清单 (frontmatter 元数据加正文说明) 声明自己.

  python scripts/presets.py --list        列出现有预设与默认值
  python scripts/presets.py --show <id>   看某个预设的清单全文与配套文件
  python scripts/presets.py --check       校验所有预设的元数据与配套文件
  python scripts/presets.py --json        供程序读取的清单

约定:
  目录名用 kebab-case; 名为 preset-skeleton 的目录是新增预设的骨架, 不是预设, 发现时跳过
  frontmatter 字段: id, name, tagline, triggers 必填; aspect, fps, bpm, dur, bgm, style, audio 可选
  预设可带 prompts/, theme.py, scene_module.py, scripts/, bgm/, genre.md 与任意说明文档
  预设声明 bgm 时, 使用该预设必须把该音频作为默认 BGM, 用户未明确要求额外音频时不得替换
"""
import argparse
import io
import json
import os
import re
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
SKILL = os.path.dirname(HERE)
TEMPLATES = os.path.join(SKILL, "templates")
SCRIPTS = os.path.join(SKILL, "scripts")

CORE_DEFAULTS = {"aspect": "16:9", "fps": 30, "bpm": 100.0, "dur": 108.0}
ASPECTS = ("16:9", "9:16", "1:1")
PROMPT_SLOTS = ("brief.md", "stage-prompt.md", "requirements.md", "coverage.md",
                "style-and-score.md", "screen-script.md", "storyboard.md")

# 预设版 theme.py 与 scene_module.py 必须保留的锚点行, 缺一条 new_project 的 patch 就会失败
THEME_ANCHORS = (
    (r"(?m)^BPM = .*$", "BPM"),
    (r"(?m)^DUR = .*$", "DUR"),
    (r"(?m)^FPS = .*$", "FPS"),
    (r"(?m)^FRAME_PREFIX = .*$", "FRAME_PREFIX"),
    (r"(?m)^W, H = .*$", "W, H"),
    (r"(?m)^SEG = \[k \* BAR for k in \([^)]*\)\]$", "SEG"),
    (r"(?m)^SEG_OF_DEMO = .*$", "SEG_OF_DEMO"),
    (r"(?m)^SCREEN_COUNT = .*$", "SCREEN_COUNT"),
)
SCENE_ANCHORS = THEME_ANCHORS + (
    (r"(?m)^SCENES = \[.*\]$", "SCENES"),
)


def parse_frontmatter(text):
    """解析 preset.md 开头的 --- 块; 返回 (元数据 dict, 正文). 只支持 key: value 一行一项."""
    lines = text.splitlines()
    if not lines or lines[0].strip() != "---":
        raise ValueError("preset.md 必须以 --- 开头的 frontmatter 起始")
    meta = {}
    end = None
    for i in range(1, len(lines)):
        line = lines[i]
        if line.strip() == "---":
            end = i
            break
        if not line.strip() or line.lstrip().startswith("#"):
            continue
        if ":" not in line:
            raise ValueError("frontmatter 第 %d 行不是 key: value 形式: %r" % (i + 1, line))
        key, _, value = line.partition(":")
        meta[key.strip()] = value.strip().strip("\"'")
    if end is None:
        raise ValueError("preset.md 的 frontmatter 没有收尾的 ---")
    body = "\n".join(lines[end + 1:]).strip()
    return meta, body


def normalize(meta):
    """把字符串元数据转成运行时类型, 返回 (规范化的 dict, 问题列表)"""
    problems = []
    out = {}
    for key in ("id", "name", "tagline", "triggers"):
        if not meta.get(key):
            problems.append("frontmatter 缺少必填字段 %s" % key)
    out["id"] = (meta.get("id") or "").strip()
    out["name"] = (meta.get("name") or "").strip()
    out["tagline"] = (meta.get("tagline") or "").strip()
    raw_triggers = meta.get("triggers") or ""
    out["triggers"] = [t.strip() for t in re.split(r"[,，;；]", raw_triggers) if t.strip()]
    if not out["triggers"]:
        problems.append("triggers 至少给一个触发词")
    out["aspect"] = (meta.get("aspect") or CORE_DEFAULTS["aspect"]).strip()
    if out["aspect"] not in ASPECTS:
        problems.append("aspect 只支持 %s, 收到 %r" % (", ".join(ASPECTS), out["aspect"]))
    for key, cast in (("fps", int), ("bpm", float), ("dur", float)):
        raw = meta.get(key)
        if raw in (None, ""):
            out[key] = CORE_DEFAULTS[key]
            continue
        try:
            out[key] = cast(float(raw)) if cast is int else cast(raw)
        except ValueError:
            problems.append("%s 必须是数字, 收到 %r" % (key, raw))
            out[key] = CORE_DEFAULTS[key]
    if out.get("fps", 1) <= 0 or out.get("bpm", 1) <= 0 or out.get("dur", 1) <= 0:
        problems.append("fps, bpm, dur 都要大于 0")
    out["style"] = (meta.get("style") or "").strip()
    out["audio"] = (meta.get("audio") or "").strip()
    out["bgm"] = (meta.get("bgm") or "").strip().replace("\\", "/")
    return out, problems


SKELETON_DIR = "preset-skeleton"


def _is_preset_dir(name):
    # 骨架目录与隐藏目录不是预设
    return name != SKELETON_DIR and not name.startswith(".")


def discover(templates_dir=None):
    """扫描 templates/ 下所有带 preset.md 的目录, 返回 [{dir, meta, body, problems}]"""
    tdir = templates_dir or TEMPLATES
    found = []
    if not os.path.isdir(tdir):
        return found
    for name in sorted(os.listdir(tdir)):
        if not _is_preset_dir(name):
            continue
        pdir = os.path.join(tdir, name)
        manifest = os.path.join(pdir, "preset.md")
        if not os.path.isdir(pdir):
            continue
        if not os.path.isfile(manifest):
            found.append({"dir": pdir, "name": name, "meta": None, "body": "",
                          "problems": ["目录 %s 缺 preset.md, 不是合法预设" % name]})
            continue
        with io.open(manifest, encoding="utf-8") as f:
            text = f.read()
        try:
            raw, body = parse_frontmatter(text)
            meta, problems = normalize(raw)
            if meta["id"] != name:
                problems.append("frontmatter id (%s) 必须与目录名 (%s) 一致" % (meta["id"], name))
        except ValueError as e:
            meta, body, problems = None, "", [str(e)]
        found.append({"dir": pdir, "name": name, "meta": meta, "body": body,
                      "problems": problems})
    return found


def load(preset_id, templates_dir=None):
    """按 id 取一个预设, 找不到或元数据不合法时抛 ValueError"""
    for item in discover(templates_dir):
        if item.get("meta") and item["meta"]["id"] == preset_id:
            if item["problems"]:
                raise ValueError("预设 %s 未通过校验: %s" % (preset_id, "; ".join(item["problems"])))
            return item
    raise ValueError("找不到预设 %r, 可用预设见: python scripts/presets.py --list" % preset_id)


def _anchor_missing(path, anchors):
    with io.open(path, encoding="utf-8") as f:
        text = f.read()
    return [name for pat, name in anchors if not re.search(pat, text)]


def validate(item):
    """校验单个预设的配套文件与 anchors; 在已有 problems 上追加并返回"""
    problems = item["problems"]
    pdir, name = item["dir"], item["name"]
    if not os.path.isfile(os.path.join(pdir, "genre.md")):
        problems.append("缺 genre.md (体裁或风格方法论)")
    meta = item.get("meta") or {}
    bgm_rel = meta.get("bgm", "")
    bgm_dir = os.path.join(pdir, "bgm")
    has_bgm_files = os.path.isdir(bgm_dir) and any(
        os.path.isfile(os.path.join(bgm_dir, fn)) and not fn.startswith(".")
        for fn in os.listdir(bgm_dir)
    )
    if bgm_rel:
        bgm_path = os.path.abspath(os.path.join(pdir, bgm_rel))
        pdir_abs = os.path.abspath(pdir)
        if os.path.commonpath([pdir_abs, bgm_path]) != pdir_abs:
            problems.append("bgm 字段必须指向预设目录内的相对路径, 收到 %r" % bgm_rel)
        elif not os.path.isfile(bgm_path):
            problems.append("bgm 字段指向的音频不存在: %s" % bgm_rel)
    elif has_bgm_files:
        problems.append("预设带 bgm/ 目录但 preset.md 未声明 bgm 字段")
    for fname in ("theme.py", "scene_module.py"):
        p = os.path.join(pdir, fname)
        if os.path.exists(p):
            miss = _anchor_missing(p, THEME_ANCHORS if fname == "theme.py" else SCENE_ANCHORS)
            if miss:
                problems.append("%s 缺少 new_project 需要的锚点: %s" % (fname, ", ".join(miss)))
    pscript_dir = os.path.join(pdir, "scripts")
    if os.path.isdir(pscript_dir):
        core = set(os.listdir(SCRIPTS)) if os.path.isdir(SCRIPTS) else set()
        for fname in sorted(os.listdir(pscript_dir)):
            if fname in core:
                problems.append("预设脚本 %s 与通用脚本同名, 预设不得覆盖通用脚本" % fname)
    pprompt_dir = os.path.join(pdir, "prompts")
    if os.path.isdir(pprompt_dir):
        for fname in sorted(os.listdir(pprompt_dir)):
            if fname not in PROMPT_SLOTS and fname.endswith(".md"):
                problems.append("prompts/ 下的 %s 不在可覆盖清单 %s 内" % (fname, ", ".join(PROMPT_SLOTS)))
    return problems


def preset_summary(item):
    meta = item["meta"] or {}
    pdir = item["dir"]
    files = []
    for root, dirs, names in os.walk(pdir):
        dirs.sort()
        for fn in sorted(names):
            files.append(os.path.relpath(os.path.join(root, fn), pdir).replace("\\", "/"))
    overrides = []
    pp = os.path.join(pdir, "prompts")
    if os.path.isdir(pp):
        overrides = sorted(f for f in os.listdir(pp) if f.endswith(".md"))
    extra_scripts = []
    ps = os.path.join(pdir, "scripts")
    if os.path.isdir(ps):
        extra_scripts = sorted(f for f in os.listdir(ps) if f.endswith(".py"))
    return {
        "id": meta.get("id", item["name"]),
        "name": meta.get("name", ""),
        "tagline": meta.get("tagline", ""),
        "triggers": meta.get("triggers", []),
        "defaults": {k: meta.get(k, CORE_DEFAULTS[k]) for k in ("aspect", "fps", "bpm", "dur")},
        "style": meta.get("style", ""),
        "audio": meta.get("audio", ""),
        "bgm": meta.get("bgm", ""),
        "dir": pdir,
        "prompt_overrides": overrides,
        "has_theme": os.path.isfile(os.path.join(pdir, "theme.py")),
        "has_scene": os.path.isfile(os.path.join(pdir, "scene_module.py")),
        "scripts": extra_scripts,
        "files": files,
        "problems": item["problems"],
    }


def format_table(items):
    lines = []
    lines.append("id      | 名称                 | 画幅 | fps | BPM  | 时长s | 触发词")
    lines.append("--------+----------------------+------+-----+------+-------+-----------------------------")
    for it in items:
        m = it["meta"] or {}
        lines.append("%-7s | %-20s | %-4s | %-3s | %-4s | %-5s | %s" % (
            m.get("id", it["name"])[:7], (m.get("name", "") or "")[:20], m.get("aspect", "-"),
            m.get("fps", "-"), m.get("bpm", "-"), m.get("dur", "-"),
            ", ".join(m.get("triggers", []))[:40]))
    return "\n".join(lines)


def main(argv=None):
    ap = argparse.ArgumentParser(description="预设层: 列出, 查看与校验 templates/ 下的预设")
    ap.add_argument("--list", action="store_true", help="列出现有预设")
    ap.add_argument("--show", metavar="ID", help="看某个预设的清单与配套文件")
    ap.add_argument("--check", action="store_true", help="校验所有预设")
    ap.add_argument("--json", action="store_true", help="输出 JSON")
    ap.add_argument("--templates", default=None, help="templates 目录, 缺省取技能内的 templates/")
    a = ap.parse_args(argv)

    items = discover(a.templates)
    for it in items:
        validate(it)

    if a.check:
        bad = 0
        for it in items:
            tag = "PASS" if not it["problems"] else "FAIL"
            print("[%s] %s" % (tag, it["name"]))
            for p in it["problems"]:
                print("       - %s" % p)
                bad += 1
        if not items:
            print("没有发现任何预设 (templates/<id>/preset.md)")
            return 1
        print("共 %d 个预设, %d 项问题" % (len(items), bad))
        return 1 if bad else 0

    if a.show:
        for it in items:
            if (it["meta"] or {}).get("id") == a.show:
                s = preset_summary(it)
                if a.json:
                    print(json.dumps(s, ensure_ascii=False, indent=2))
                else:
                    print("目录: %s" % s["dir"])
                    print("清单: %s/preset.md" % s["dir"])
                    print("默认值: 画幅 %s, %d fps, BPM %s, 时长 %s 秒" % (
                        s["defaults"]["aspect"], s["defaults"]["fps"],
                        s["defaults"]["bpm"], s["defaults"]["dur"]))
                    print("触发词: %s" % ", ".join(s["triggers"]))
                    if s["bgm"]:
                        print("自带 BGM: %s (使用模板时必须直接作为默认配乐, 用户明确要求额外音频时才替换)" % s["bgm"])
                    if s["prompt_overrides"]:
                        print("确认单覆盖件: %s" % ", ".join(s["prompt_overrides"]))
                    print("自带 theme.py: %s; 自带 scene_module.py: %s" % (s["has_theme"], s["has_scene"]))
                    if s["scripts"]:
                        print("预设脚本: %s" % ", ".join(s["scripts"]))
                    print("文件: %s" % ", ".join(s["files"]))
                    for p in s["problems"]:
                        print("  [问题] %s" % p)
                return 0
        print("找不到预设 %r" % a.show)
        return 1

    # 缺省与 --list 相同
    if a.json:
        print(json.dumps([preset_summary(it) for it in items], ensure_ascii=False, indent=2))
    else:
        if not items:
            print("没有发现任何预设 (templates/<id>/preset.md)")
            return 1
        print(format_table(items))
    return 0


if __name__ == "__main__":
    sys.exit(main())