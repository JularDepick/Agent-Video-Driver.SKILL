#!/usr/bin/env python3
"""Validate project Markdown documents using the shared doc_lint module."""
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
HERE = Path(__file__).resolve().parent
for shared in (HERE.parents[1] / "scripts", HERE / "shared"):
    if (shared / "doc_lint.py").is_file():
        sys.path.insert(0, str(shared))
        break

from doc_lint import lint_paths  # noqa: E402

targets = sorted((ROOT / "docs").glob("*.md"))
for name in ("AGENTS.project.md", "README.md", "scripts/README.md"):
    path = ROOT / name
    if path.exists():
        targets.append(path)

total = lint_paths(ROOT, targets)
sys.exit(1 if total else 0)