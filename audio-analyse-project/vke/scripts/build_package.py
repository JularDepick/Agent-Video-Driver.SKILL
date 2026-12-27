#!/usr/bin/env python3
"""Assemble the VKE analysis asset package and verify its manifest and BGM checksum."""
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
HERE = Path(__file__).resolve().parent
for shared in (HERE.parents[1] / "scripts", HERE / "shared"):
    if (shared / "artifact_zip.py").is_file():
        sys.path.insert(0, str(shared))
        break

from artifact_zip import build_asset_package  # noqa: E402

PKG_NAME = "vke-we-never-bgm-package-v1.0.0"
STAGE = ROOT / "release" / "asset_package" / PKG_NAME
ZIP_PATH = ROOT / "release" / f"{PKG_NAME}.zip"
SOURCE_MP3 = "../../agent-video-driver/templates/vke/bgm/we-never.mp3"
EXPECTED_MP3_MD5 = "828fd2d20c04d5099fed1c3b4045c453"

FILES = [
    ("README.md", "README.md"),
    ("AGENTS.md", "AGENTS.md"),
    ("AGENTS.project.md", "AGENTS.project.md"),
    (".gitignore", ".gitignore"),
    ("docs/audio-rhythm-analysis.md", "docs/audio-rhythm-analysis.md"),
    ("docs/douyin-topic-ecosystem.md", "docs/douyin-topic-ecosystem.md"),
    ("docs/bgm-beat-sync-patterns.md", "docs/bgm-beat-sync-patterns.md"),
    ("docs/douyin-style-production.md", "docs/douyin-style-production.md"),
    ("docs/we-never-beat-segments.md", "docs/we-never-beat-segments.md"),
    ("docs/we-never-usage-guide.md", "docs/we-never-usage-guide.md"),
    (SOURCE_MP3, "audio/we-never.mp3"),
    ("analysis/README.md", "analysis/README.md"),
    ("analysis/beats.csv", "analysis/beats.csv"),
    ("analysis/drum_hits.csv", "analysis/drum_hits.csv"),
    ("analysis/bar_features.csv", "analysis/bar_features.csv"),
    ("analysis/segments.json", "analysis/segments.json"),
    ("analysis/summary.json", "analysis/summary.json"),
    ("analysis/figures/overview.png", "analysis/figures/overview.png"),
    ("analysis/figures/bar-structure.png", "analysis/figures/bar-structure.png"),
    ("analysis/figures/drum-pattern.png", "analysis/figures/drum-pattern.png"),
    ("analysis/figures/zoom-bars-9-12.png", "analysis/figures/zoom-bars-9-12.png"),
    ("analysis/figures/breakdown.png", "analysis/figures/breakdown.png"),
    ("scripts/analyze_audio.py", "scripts/analyze_audio.py"),
    ("scripts/build_package.py", "scripts/build_package.py"),
    ("../scripts/audio_io.py", "scripts/shared/audio_io.py"),
    ("../scripts/audio_features.py", "scripts/shared/audio_features.py"),
    ("../scripts/beat_grid.py", "scripts/shared/beat_grid.py"),
    ("../scripts/artifact_zip.py", "scripts/shared/artifact_zip.py"),
    ("../scripts/README.md", "scripts/shared/README.md"),
]

# 打包前把仓库内相对链接改写为包内布局下的有效链接:
# 共享脚本在包内位于 scripts/shared/, 源 BGM 副本在包内位于 audio/.
LINK_REWRITES = {
    "../scripts/": "scripts/shared/",
    "../../agent-video-driver/templates/vke/bgm/we-never.mp3": "audio/we-never.mp3",
}


def main() -> int:
    result = build_asset_package(
        ROOT,
        PKG_NAME,
        FILES,
        ZIP_PATH,
        stage_dir=STAGE,
        checksum_dest="audio/we-never.mp3",
        expected_checksum=EXPECTED_MP3_MD5,
        link_rewrites=LINK_REWRITES,
    )
    if result.get("ok") and Path(result["zip"]).is_absolute():
        result["zip"] = str(Path(result["zip"]).resolve().relative_to(ROOT))
    print(json.dumps(result, ensure_ascii=False, indent=2))
    return 0 if result.get("ok") else 1


if __name__ == "__main__":
    sys.exit(main())