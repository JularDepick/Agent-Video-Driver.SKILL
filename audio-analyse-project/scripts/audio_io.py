#!/usr/bin/env python3
"""Shared audio decoding and path helpers for BGM analysis projects."""

import argparse
import hashlib
import json
import os
import subprocess
from pathlib import Path

import numpy as np


def require_binary(name: str) -> None:
    if not any((Path(p) / (name + ".exe")).exists() or (Path(p) / name).exists() for p in os.environ.get("PATH", "").split(os.pathsep)):
        raise FileNotFoundError(f"Required executable not found in PATH: {name}")


def run_ffmpeg(src: str | Path, dst: str | Path, sr: int = 22050, channels: int = 1, fmt: str = "f32le") -> Path:
    require_binary("ffmpeg")
    dst = Path(dst)
    dst.parent.mkdir(parents=True, exist_ok=True)
    cmd = ["ffmpeg", "-v", "error", "-y", "-i", str(src), "-f", fmt, "-ac", str(channels), "-ar", str(sr)]
    if fmt == "wav":
        cmd += ["-c:a", "pcm_s16le"]
    cmd.append(str(dst))
    subprocess.run(cmd, check=True)
    return dst


def decode_f32(src: str | Path, dst: str | Path, sr: int = 22050, channels: int = 1) -> Path:
    return run_ffmpeg(src, dst, sr=sr, channels=channels, fmt="f32le")


def decode_wav(src: str | Path, dst: str | Path, sr: int = 44100, channels: int = 1) -> Path:
    return run_ffmpeg(src, dst, sr=sr, channels=channels, fmt="wav")


def read_f32(path: str | Path, channels: int = 1) -> np.ndarray:
    arr = np.fromfile(path, dtype=np.float32)
    if channels > 1:
        arr = arr.reshape(-1, channels)
    return arr


def read_wav_mono(path: str | Path) -> tuple[int, np.ndarray]:
    from scipy.io import wavfile

    sr, data = wavfile.read(path)
    x = data.astype(np.float32)
    if np.issubdtype(data.dtype, np.integer):
        x /= float(np.iinfo(data.dtype).max + 1)
    if x.ndim > 1:
        x = x.mean(axis=1)
    return int(sr), x


def probe(src: str | Path) -> dict:
    require_binary("ffprobe")
    cmd = ["ffprobe", "-v", "error", "-show_format", "-show_streams", "-of", "json", str(src)]
    out = subprocess.run(cmd, check=True, capture_output=True, text=True).stdout
    return json.loads(out)


def file_md5(path: str | Path) -> str:
    h = hashlib.md5()
    with open(path, "rb") as fp:
        for chunk in iter(lambda: fp.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def resolve_preset_bgm(project_root: str | Path, preset: str, filename: str, env_var: str | None = None) -> Path:
    """Resolve the canonical BGM in agent-video-driver/templates/<preset>/bgm/."""
    override = os.environ.get(env_var, "") if env_var else ""
    if override:
        path = Path(override).expanduser()
    else:
        repo_root = Path(project_root).resolve().parent.parent
        path = repo_root / "agent-video-driver" / "templates" / preset / "bgm" / filename
    if not path.is_file():
        raise FileNotFoundError(f"BGM not found: {path}. Override with {env_var or 'BGM_SRC'} or restore the template BGM file.")
    return path


def _main() -> int:
    parser = argparse.ArgumentParser(description="Shared audio decoding CLI.")
    sub = parser.add_subparsers(dest="command", required=True)

    p_f32 = sub.add_parser("decode-f32", help="Decode audio to raw float32 PCM.")
    p_f32.add_argument("src")
    p_f32.add_argument("dst")
    p_f32.add_argument("--sr", type=int, default=22050)
    p_f32.add_argument("--channels", type=int, default=1)

    p_wav = sub.add_parser("decode-wav", help="Decode audio to 16-bit PCM WAV.")
    p_wav.add_argument("src")
    p_wav.add_argument("dst")
    p_wav.add_argument("--sr", type=int, default=44100)
    p_wav.add_argument("--channels", type=int, default=1)

    p_probe = sub.add_parser("probe", help="Print ffprobe JSON metadata.")
    p_probe.add_argument("src")

    p_md5 = sub.add_parser("md5", help="Print file MD5.")
    p_md5.add_argument("src")

    args = parser.parse_args()
    if args.command == "decode-f32":
        print(decode_f32(args.src, args.dst, sr=args.sr, channels=args.channels))
    elif args.command == "decode-wav":
        print(decode_wav(args.src, args.dst, sr=args.sr, channels=args.channels))
    elif args.command == "probe":
        print(json.dumps(probe(args.src), ensure_ascii=False, indent=2))
    elif args.command == "md5":
        print(file_md5(args.src))
    return 0


if __name__ == "__main__":
    raise SystemExit(_main())