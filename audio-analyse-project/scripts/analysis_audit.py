#!/usr/bin/env python3
"""Audit audio analysis project naming, encodings, data formats and manifest coverage."""
import argparse
import csv
import json
import re
import sys
import zipfile
from pathlib import Path

DATA_RE = re.compile(r"^[a-z][a-z0-9]*(?:_[a-z0-9]+)*\.(?:csv|json|npz|npy)$")
DOC_DATA_RE = re.compile(r"^[a-z][a-z0-9]*(?:_[a-z0-9]+)*\.md$")
KEBAB_RE = re.compile(r"^[a-z][a-z0-9]*(?:-[a-z0-9]+)*\.(?:md|png)$")
BAD_JSON_CONSTANTS = {"NaN": float("nan"), "Infinity": float("inf"), "-Infinity": float("-inf")}
RESERVED_SHARED = {
    "analysis_audit.py",
    "artifact_zip.py",
    "audio_features.py",
    "audio_io.py",
    "beat_grid.py",
    "doc_lint.py",
}


def check_text_bytes(path, issues):
    raw = path.read_bytes()
    if raw.startswith(b"\xef\xbb\xbf"):
        issues.append(f"{path}: UTF-8 BOM is not allowed")
    if b"\r" in raw:
        issues.append(f"{path}: CR line ending found, use LF")
    try:
        return raw.decode("utf-8")
    except UnicodeDecodeError as exc:
        issues.append(f"{path}: invalid UTF-8: {exc}")
        return None


def reject_constant(value):
    raise ValueError(f"non-standard JSON constant {value}")


def check_csv(path, issues):
    text = check_text_bytes(path, issues)
    if text is None:
        return
    rows = list(csv.reader(text.splitlines()))
    if not rows or not rows[0] or all(not c.strip() for c in rows[0]):
        issues.append(f"{path}: missing CSV header")
        return
    width = len(rows[0])
    for idx, row in enumerate(rows[1:], start=2):
        if not row or all(not c.strip() for c in row):
            issues.append(f"{path}: blank row at line {idx}")
        elif len(row) != width:
            issues.append(f"{path}: line {idx} has {len(row)} columns, expected {width}")


def check_json(path, issues):
    text = check_text_bytes(path, issues)
    if text is None:
        return
    try:
        data = json.loads(text, parse_constant=reject_constant)
    except ValueError as exc:
        issues.append(f"{path}: invalid JSON: {exc}")
        return
    if not isinstance(data, (dict, list)):
        issues.append(f"{path}: top-level JSON value must be object or array")
    if not text.endswith("\n"):
        issues.append(f"{path}: missing trailing newline")


def npy_header(data, label, issues):
    if not data.startswith(b"\x93NUMPY"):
        issues.append(f"{label}: not a valid NPY header")
        return
    try:
        major = data[6]
        if major == 1:
            hlen = int.from_bytes(data[8:10], "little")
            header = data[10:10 + hlen].decode("latin1")
        else:
            hlen = int.from_bytes(data[8:12], "little")
            header = data[12:12 + hlen].decode("latin1")
    except Exception as exc:
        issues.append(f"{label}: unreadable NPY header: {exc}")
        return
    descr = re.search(r"'descr'\s*:\s*'([^']+)'", header)
    if descr and "O" in descr.group(1):
        issues.append(f"{label}: object arrays are not allowed")


def check_npy(path, issues):
    npy_header(path.read_bytes(), str(path), issues)


def check_npz(path, issues):
    if not zipfile.is_zipfile(path):
        issues.append(f"{path}: not a valid NPZ zip archive")
        return
    with zipfile.ZipFile(path) as zf:
        names = zf.namelist()
        if not names:
            issues.append(f"{path}: empty NPZ archive")
        for name in names:
            if not name.endswith(".npy"):
                issues.append(f"{path}: unexpected archive member {name}")
                continue
            npy_header(zf.read(name), f"{path}:{name}", issues)


def check_png(path, issues):
    if path.read_bytes()[:8] != b"\x89PNG\r\n\x1a\n":
        issues.append(f"{path}: not a valid PNG file")


def audit_project(project):
    issues = []
    analysis = project / "analysis"
    manifest = analysis / "README.md"
    scripts_dir = project / "scripts"
    for name in sorted(RESERVED_SHARED):
        if (scripts_dir / name).exists():
            issues.append(f"{path_label(project, scripts_dir / name)}: shared generic script must not be copied into project scripts/")
    for doc_name in ("README.md", "AGENTS.project.md"):
        doc = project / doc_name
        if not doc.is_file():
            issues.append(f"{path_label(project, doc)}: missing project document")
            continue
        text = doc.read_text(encoding="utf-8-sig")
        if "(../scripts/README.md)" not in text:
            issues.append(f"{path_label(project, doc)}: must link shared scripts overview via ../scripts/README.md")
    if not analysis.is_dir():
        return [*issues, f"{project}: missing analysis/ directory"]
    if not manifest.is_file():
        issues.append(f"{path_label(project, manifest)}: missing data manifest")
        manifest_text = ""
    else:
        manifest_text = check_text_bytes(manifest, issues) or ""

    for path in sorted(analysis.rglob("*")):
        if not path.is_file():
            continue
        rel = path.relative_to(analysis)
        label = path_label(project, path)
        parts = rel.parts
        name = path.name
        if len(parts) > 2:
            issues.append(f"{label}: data files must stay at analysis/ root, figures/ or research/")
            continue
        if len(parts) == 2 and parts[0] not in ("figures", "research"):
            issues.append(f"{label}: unsupported subdirectory {parts[0]}")
            continue
        if parts[0] == "figures":
            if not KEBAB_RE.match(name) or path.suffix != ".png":
                issues.append(f"{label}: figures must use lowercase kebab-case .png names")
            else:
                check_png(path, issues)
            if name not in manifest_text:
                issues.append(f"{label}: not listed in analysis/README.md")
            continue
        if parts[0] == "research":
            if name == "README.md":
                check_text_bytes(path, issues)
            elif not KEBAB_RE.match(name) or path.suffix != ".md":
                issues.append(f"{label}: research files must use lowercase kebab-case .md names")
            else:
                check_text_bytes(path, issues)
                if name not in manifest_text:
                    issues.append(f"{label}: not listed in analysis/README.md")
            continue
        if name == "README.md":
            continue
        if path.suffix in (".csv", ".json", ".npz", ".npy"):
            if not DATA_RE.match(name):
                issues.append(f"{label}: data files must use lowercase snake_case names")
        elif path.suffix == ".md":
            if not DOC_DATA_RE.match(name):
                issues.append(f"{label}: markdown data files must use lowercase snake_case names")
        else:
            issues.append(f"{label}: unsupported file type")
            continue
        if name.endswith(".npz.npy"):
            issues.append(f"{label}: double extension .npz.npy is not allowed")
        if name not in manifest_text:
            issues.append(f"{label}: not listed in analysis/README.md")
        if path.suffix == ".csv":
            check_csv(path, issues)
        elif path.suffix == ".json":
            check_json(path, issues)
        elif path.suffix == ".npz":
            check_npz(path, issues)
        elif path.suffix == ".npy":
            check_npy(path, issues)
        elif path.suffix == ".md":
            check_text_bytes(path, issues)
    return issues


def path_label(project, path):
    try:
        return str(path.relative_to(project.parent))
    except ValueError:
        return str(path)


def main():
    parser = argparse.ArgumentParser(description="Audit audio analysis project data formats.")
    parser.add_argument("projects", nargs="+", type=Path, help="audio analysis project directories")
    args = parser.parse_args()
    all_issues = []
    for item in args.projects:
        project = item.resolve()
        if not (project / "AGENTS.project.md").is_file():
            all_issues.append(f"{project}: not an audio analysis project root")
            continue
        issues = audit_project(project)
        if issues:
            print(f"FAIL {project.name}")
            for issue in issues:
                print("  -", issue)
            all_issues.extend(issues)
        else:
            print(f"PASS {project.name}")
    return 1 if all_issues else 0


if __name__ == "__main__":
    sys.exit(main())