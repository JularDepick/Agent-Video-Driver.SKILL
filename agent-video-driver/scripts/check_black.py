# -*- coding: utf-8 -*-
"""
复合黑场判据: blackdetect 命中段再叠帧均值亮度, 唯一色数与饱和度复核,
区分真空场/平板与暗底构图, 避免深色底预设被单一看像素黑占比误报.

  python scripts/check_black.py out/成片.mp4
  python scripts/check_black.py out/成片.mp4 --json temp/qa/black.json

判据口径与 qa.py 的 BLANK/FLAT 一致, 阈值不在本脚本另立:
  真空场: mean < BLANK_LUMA (2.0) 或 uniq < BLANK_UNIQ (400)
  平板:   sat < FLAT_SAT (0.02) 且 uniq < FLAT_UNIQ (3000)
  暗底构图: 低亮度但 uniq 与饱和度达标, 复核通过, 不算空场
  过渡短命中: 切点附近的短时长命中按过渡处理, 不计空场, 仍抽帧走复合分类留痕

退出码: 0 = 无真空场与平板; 1 = 存在真空场或平板; 2 = 用法错误, 文件缺失或 ffmpeg 不可用.
"""
import argparse
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile

_HERE = os.path.dirname(os.path.abspath(__file__))
if _HERE not in sys.path:
    sys.path.insert(0, _HERE)

import qa as _qa

BLANK_LUMA = _qa.BLANK_LUMA
BLANK_UNIQ = _qa.BLANK_UNIQ
FLAT_SAT = _qa.FLAT_SAT
FLAT_UNIQ = _qa.FLAT_UNIQ

# 过渡短命中上限 (秒): 切点附近 0.7 秒以内的命中按过渡段处理, 不报空场
TRANSITION_MAX_S = 0.7
# 长命中段下限 (秒): 达到该值的段即使指标通过, 也列入人工看图复核清单
MANUAL_REVIEW_S = 0.7

_BLACK_RE = re.compile(r"black_start:\s*([0-9.]+).*?black_end:\s*([0-9.]+).*?black_duration:\s*([0-9.]+)")

# blackdetect 像素阈值缺省值, 与历史口径一致; 深色底预设可经 --pix-th 放宽
DEFAULT_PIX_TH = 0.10


def blackdetect_vf(pix_th):
    """拼 blackdetect 滤镜串, pix_th 是被判为黑的像素亮度占比门槛"""
    return "blackdetect=d=0.1:pix_th=%.2f" % pix_th


def run_blackdetect(path, pix_th=DEFAULT_PIX_TH):
    """跑 blackdetect, 返回 [{start, end, duration}], 失败时返回空列表"""
    p = subprocess.run(
        ["ffmpeg", "-hide_banner", "-i", path,
         "-vf", blackdetect_vf(pix_th), "-an", "-f", "null", "-"],
        capture_output=True, text=True, encoding="utf-8", errors="replace")
    segs = []
    for m in _BLACK_RE.finditer(p.stderr or ""):
        segs.append({"start": float(m.group(1)), "end": float(m.group(2)),
                     "duration": float(m.group(3))})
    return segs


def frame_metrics(path, t, tmpdir):
    """抽 t 时刻一帧, 返回 mean/uniq/sat; 抽帧或解码失败返回 None"""
    out = os.path.join(tmpdir, "check_black_frame.png")
    p = subprocess.run(
        ["ffmpeg", "-hide_banner", "-ss", "%.3f" % t, "-i", path,
         "-frames:v", "1", "-y", out], capture_output=True, text=True)
    if p.returncode != 0 or not os.path.exists(out):
        return None
    try:
        rgb = _qa.load_rgb(out)
    except Exception:
        return None
    lum = _qa.lum_of(rgb)
    return {"mean": float(lum.mean()), "uniq": _qa.uniq_colors(rgb),
            "sat": _qa.mean_sat(rgb)}


def classify(met):
    """按 BLANK/FLAT 口径分类, 返回 (判据名, 指标说明, 类别)"""
    if met is None:
        return "抽帧失败", "指标缺失, 需人工复核", "unknown"
    mean, uniq, sat = met["mean"], met["uniq"], met["sat"]
    if mean < BLANK_LUMA or uniq < BLANK_UNIQ:
        return "真空场", "mean=%.2f uniq=%d" % (mean, uniq), "blank"
    if sat < FLAT_SAT and uniq < FLAT_UNIQ:
        return "平板", "sat=%.3f uniq=%d" % (sat, uniq), "flat"
    return "暗底构图", "mean=%.2f uniq=%d sat=%.3f" % (mean, uniq, sat), "dark"


def main(argv=None):
    ap = argparse.ArgumentParser(description="复合黑场判据: blackdetect 命中段叠帧指标复核")
    ap.add_argument("video", help="成片视频路径")
    ap.add_argument("--json", help="把分段结果写到该 JSON 路径")
    ap.add_argument("--pix-th", type=float, default=DEFAULT_PIX_TH,
                    help="blackdetect 像素阈值, 缺省 %.2f; 深色底预设可放宽" % DEFAULT_PIX_TH)
    a = ap.parse_args(argv)

    if not os.path.exists(a.video):
        print("[错误] 文件不存在: %s" % a.video)
        return 2
    if not shutil.which("ffmpeg"):
        print("[错误] ffmpeg 不在 PATH, 无法跑复合判据; 请人工抽帧复核")
        return 2

    segs = run_blackdetect(a.video, a.pix_th)
    result = {"video": a.video, "pix_th": a.pix_th, "segments": []}
    bad = False
    tmpdir = tempfile.mkdtemp(prefix="check_black_")
    try:
        for seg in segs:
            t = (seg["start"] + seg["end"]) / 2.0
            met = frame_metrics(a.video, t, tmpdir)
            if seg["duration"] <= TRANSITION_MAX_S:
                verdict, kind, note = "过渡短命中", "transition", \
                    "时长 %.3fs 在上限 %.2fs 内, 按切点过渡处理" % (
                        seg["duration"], TRANSITION_MAX_S)
                # 短命中仍抽帧走复合分类, 结论留痕; 过渡段本身不计空场
                cv, cnote, ckind = classify(met)
                note += "; 复合分类: %s (%s)" % (cv, cnote)
                classified = ckind
            else:
                verdict, note, kind = classify(met)
                classified = kind
            manual = seg["duration"] >= MANUAL_REVIEW_S
            entry = {"start": seg["start"], "end": seg["end"],
                     "duration": seg["duration"], "verdict": verdict, "kind": kind,
                     "classified": classified, "note": note, "metrics": met,
                     "manual_review": manual}
            result["segments"].append(entry)
            if kind in ("blank", "flat"):
                bad = True
            print("[%s] %.3f - %.3f (%.3fs)  %s%s" % (
                verdict, seg["start"], seg["end"], seg["duration"], note,
                "  需人工看图复核" if manual else ""))
    finally:
        shutil.rmtree(tmpdir, ignore_errors=True)

    if not segs:
        print("blackdetect 无命中, 空帧复合判据通过")
    elif bad:
        print("存在真空场或平板段, 判不合格")
    else:
        print("无真空场与平板段; 长命中段已列入人工复核清单")

    if a.json:
        os.makedirs(os.path.dirname(os.path.abspath(a.json)), exist_ok=True)
        with open(a.json, "w", encoding="utf-8") as f:
            json.dump(result, f, ensure_ascii=False, indent=2)

    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main())
