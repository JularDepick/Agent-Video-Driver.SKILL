#!/usr/bin/env python3
"""Shared Markdown lint checks for BGM analysis project documents."""

import argparse
import re
import sys
from pathlib import Path

BANNED_PUNCT = {"（": "(", "）": ")", "，": ",", "；": ";", "【": "[", "】": "]"}
BANNED_WORDS = ["耗时", "工时", "预计", "预估", "预期效果", "预期收益", "时间顺序"]
EMOJI_RE = re.compile(
    "[\U0001F000-\U0001FAFF\U00002600-\U000027BF\U0001F1E6-\U0001F1FF\u2b50\u2b55\u2705\u274c\u274e\u2795\u2796\u2797\u2b1b\u2b1c]"
)
SEP_CELL_RE = re.compile(r"^:?-{3,}:?$")


def split_row(line: str):
    s = line.strip()
    if s.startswith("|"):
        s = s[1:]
    if s.endswith("|") and not s.endswith("\\|"):
        s = s[:-1]
    return [c.strip() for c in re.split(r"(?<!\\)\|", s)]


def check_markdown(path, banned_punct=None, banned_words=None, centered_tables=True):
    banned_punct = BANNED_PUNCT if banned_punct is None else banned_punct
    banned_words = BANNED_WORDS if banned_words is None else banned_words
    errors = []
    lines = Path(path).read_text(encoding="utf-8").splitlines()
    in_code = False
    table = []

    def flush_table():
        nonlocal table
        if not table:
            return
        start = table[0][0]
        if len(table) < 2:
            errors.append(f"第 {start} 行: 表格缺少分隔行")
            table = []
            return
        widths = {len(cells) for _, cells in table}
        if len(widths) != 1:
            for ln, cells in table:
                if len(cells) != len(table[0][1]):
                    errors.append(f"第 {ln} 行: 表格列数 {len(cells)} 与表头 {len(table[0][1])} 不一致")
        if any(SEP_CELL_RE.match(c) for c in table[0][1]):
            errors.append(f"第 {start} 行: 表头行被误写为分隔行")
        sep = table[1][1]
        if not all(SEP_CELL_RE.match(c) for c in sep):
            errors.append(f"第 {start + 1} 行: 分隔行单元格应全部为 :---: 形式")
        elif centered_tables and not all(c == ":---:" for c in sep):
            errors.append(f"第 {start + 1} 行: 分隔行应统一写作 |:---:|")
        table = []

    for i, line in enumerate(lines, 1):
        if line.strip().startswith("```"):
            flush_table()
            in_code = not in_code
            continue
        if in_code:
            continue
        for ch, rep in banned_punct.items():
            if ch in line:
                errors.append(f"第 {i} 行: 含全角标点 {ch}, 应改为 {rep}")
        m = EMOJI_RE.search(line)
        if m:
            errors.append(f"第 {i} 行: 含 emoji 字符 {m.group(0)!r}")
        for w in banned_words:
            if w in line:
                errors.append(f"第 {i} 行: 含内容禁忌词「{w}」")
        if line.strip().startswith("|"):
            table.append((i, split_row(line)))
        else:
            flush_table()
    flush_table()
    return errors


def lint_paths(root, targets, banned_punct=None, banned_words=None):
    root = Path(root).resolve()
    total = 0
    for target in targets:
        path = Path(target)
        if not path.is_absolute():
            path = root / path
        if not path.exists():
            print(f"[WARN] 目标不存在, 已跳过: {target}")
            continue
        errs = check_markdown(path, banned_punct=banned_punct, banned_words=banned_words)
        try:
            rel = path.resolve().relative_to(root)
        except ValueError:
            rel = path
        if errs:
            total += len(errs)
            print(f"[FAIL] {rel}: {len(errs)} 处")
            for e in errs[:80]:
                print("   ", e)
        else:
            print(f"[PASS] {rel}")
    if total:
        print(f"合计 {total} 处问题")
    else:
        print("全部通过")
    return total


def main(argv=None):
    parser = argparse.ArgumentParser(description="Lint Markdown documents for BGM analysis projects.")
    parser.add_argument("paths", nargs="+", help="Markdown files, relative to --root when not absolute.")
    parser.add_argument("--root", default=".", help="Base directory used to resolve paths and display relative names.")
    args = parser.parse_args(argv)
    return 1 if lint_paths(args.root, args.paths) else 0


if __name__ == "__main__":
    raise SystemExit(main())