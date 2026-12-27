#!/usr/bin/env python3
"""Shared deterministic asset package builder for BGM analysis projects."""

import hashlib
import json
import os
import shutil
import zipfile
from pathlib import Path


def md5_bytes(data: bytes) -> str:
    return hashlib.md5(data).hexdigest()


def md5_file(path: str | Path) -> str:
    h = hashlib.md5()
    with open(path, "rb") as fp:
        for chunk in iter(lambda: fp.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def normalize_entries(entries):
    result = []
    for entry in entries:
        if isinstance(entry, dict):
            result.append((entry["src"], entry.get("dest", entry["src"])))
        elif isinstance(entry, (tuple, list)) and len(entry) == 2:
            result.append((entry[0], entry[1]))
        else:
            result.append((entry, entry))
    return result


def build_asset_package(root, package_name, entries, zip_path, stage_dir=None, checksum_dest=None, expected_checksum=None, link_rewrites=None):
    """Copy entries into a staging directory, build a zip and optionally verify a packaged file checksum.

    link_rewrites: 可选 {旧前缀: 新前缀}, 打包前在暂存目录的 .md 链接上做替换,
    用于把仓库内相对链接改写为包内布局下的有效链接。
    """
    root = Path(root).resolve()
    zip_path = Path(zip_path)
    stage = Path(stage_dir) if stage_dir else zip_path.parent / "asset_package" / package_name
    normalized = normalize_entries(entries)

    missing = [src for src, _ in normalized if not (root / src).is_file()]
    if missing:
        return {"ok": False, "error": "missing_files", "files": missing}

    if checksum_dest and expected_checksum:
        source_for_checksum = next((src for src, dest in normalized if dest == checksum_dest), None)
        if not source_for_checksum:
            return {"ok": False, "error": "checksum_member_not_in_entries", "file": checksum_dest}
        actual = md5_file(root / source_for_checksum)
        if actual != expected_checksum:
            return {"ok": False, "error": "checksum_mismatch", "actual": actual, "expected": expected_checksum}

    if stage.exists():
        shutil.rmtree(stage)
    stage.mkdir(parents=True)
    for src_rel, dest_rel in normalized:
        dst = stage / dest_rel
        dst.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(root / src_rel, dst)
        os.chmod(dst, 0o644)

    if link_rewrites:
        for _, dest_rel in normalized:
            if not dest_rel.endswith(".md"):
                continue
            doc = stage / dest_rel
            txt = doc.read_text(encoding="utf-8")
            for old, new in link_rewrites.items():
                txt = txt.replace(old, new)
            doc.write_text(txt, encoding="utf-8")

    zip_path.parent.mkdir(parents=True, exist_ok=True)
    if zip_path.exists():
        zip_path.unlink()
    with zipfile.ZipFile(zip_path, "w", compression=zipfile.ZIP_DEFLATED, compresslevel=9) as zf:
        for _, dest_rel in normalized:
            zf.write(stage / dest_rel, arcname=f"{package_name}/{dest_rel}")
        directories = sorted(
            {
                f"{package_name}/" + "/".join(dest_rel.split("/")[:i]) + "/"
                for _, dest_rel in normalized
                for i in range(1, len(dest_rel.split("/")))
            }
        )
        for entry in directories:
            info = zipfile.ZipInfo(entry)
            info.external_attr = (0o40755 << 16) | 0x10
            zf.writestr(info, b"")

    dest_rels = [dest for _, dest in normalized]
    with zipfile.ZipFile(zip_path) as zf:
        bad = zf.testzip()
        names = [n for n in zf.namelist() if not n.endswith("/")]
        expected_names = [f"{package_name}/{rel}" for rel in dest_rels]
        missing_in_zip = sorted(set(expected_names) - set(names))
        extra_in_zip = sorted(set(names) - set(expected_names))
        checksum_member = f"{package_name}/{checksum_dest}" if checksum_dest else None
        actual_checksum = md5_bytes(zf.read(checksum_member)) if checksum_member and not missing_in_zip and expected_checksum else None

    ok = bad is None and not missing_in_zip and not extra_in_zip
    if expected_checksum:
        ok = ok and actual_checksum == expected_checksum

    return {
        "ok": ok,
        "package": package_name,
        "zip": str(zip_path),
        "zip_bytes": zip_path.stat().st_size,
        "zip_md5": md5_bytes(zip_path.read_bytes()),
        "file_count": len(normalized),
        "missing_in_zip": missing_in_zip,
        "extra_in_zip": extra_in_zip,
        "bad_member": bad,
        "checksum_in_zip": actual_checksum,
    }


if __name__ == "__main__":
    print(json.dumps({"hint": "Import build_asset_package from a project packaging script."}, ensure_ascii=False))