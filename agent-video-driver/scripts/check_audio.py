# -*- coding: utf-8 -*-
"""
配乐客观验收: 实测集成响度, LRA, 真峰与削波, 对照 video_conf 的验收门槛

  python scripts/check_audio.py audio/score.wav
  python scripts/check_audio.py audio/score.wav --from 120 --to 180
  python scripts/check_audio.py audio/score.mp3

判据 (阈值唯一真源是 scripts/video_conf.py):
  集成响度 I      落在 [LUFS_MIN, LUFS_MAX]
  真峰 TP         不超过 TRUE_PEAK_CEILING (dBTP)
  削波            f32 解码样本绝对值不顶到 ±1.0
  LRA             只读数不判 (门槛常量待 video_conf 补充, 见报告遗留项)

口径档位 (--stage):
  final (缺省) 成片闭环后复测: 响度/真峰/削波都按硬门槛, 出界即不合格
  stem         混音前配乐 stem: 响度/真峰出界只记待闭环提示, 不拦交付;
               削波等硬错误仍判不合格, 真峰量不出来也不放行

量测口径: ebur128 滤镜出集成响度, LRA 与真峰; f32le 解码后逐样本扫削波与峰值.
单声道, 立体声, 24-bit WAV 与 ffmpeg 可解码的 MP3 等都由 ffmpeg 统一解码,
脚本本身不按声道数或位宽硬编码, 不强依赖 numpy.

退出码: 0 达标或 stem 档仅剩待闭环提示; 1 判据不合格; 2 用法或环境错误
(缺 ffmpeg/ffprobe, 文件读不了, 量测结果不完整).
"""
import argparse
import array
import os
import re
import shutil
import subprocess
import sys

_HERE = os.path.dirname(os.path.abspath(__file__))
if _HERE not in sys.path:
    sys.path.insert(0, _HERE)
import video_conf as _vc


def _run(cmd):
    p = subprocess.run(cmd, capture_output=True, text=True,
                       encoding="utf-8", errors="replace")
    return p.returncode, (p.stdout or ""), (p.stderr or "")


def _run_raw(cmd):
    p = subprocess.run(cmd, capture_output=True)
    return p.returncode, (p.stdout or b""), p.stderr.decode("utf-8", "replace")


def probe(path):
    """读流信息: 编码名, 声道数, 采样率, 时长; 返回 (info, 错误)"""
    exe = shutil.which("ffprobe")
    if not exe:
        return None, "PATH 里找不到 ffprobe"
    code, out, err = _run([exe, "-v", "error", "-show_entries",
                           "format=duration:stream=codec_name,channels,sample_rate",
                           "-of", "json", path])
    if code != 0:
        return None, err.strip() or "ffprobe 读取失败"
    import json
    try:
        js = json.loads(out or "{}")
    except ValueError:
        return None, "ffprobe 输出不是合法 JSON"
    fmt = js.get("format") or {}
    st = (js.get("streams") or [{}])[0]
    info = {"codec": st.get("codec_name") or "?",
            "channels": st.get("channels"),
            "sample_rate": st.get("sample_rate"),
            "duration": fmt.get("duration")}
    return info, None


def ebur128(path, t_from, t_to):
    """ebur128 实测集成响度, LRA, 真峰; 返回 (dict, 错误)"""
    exe = shutil.which("ffmpeg")
    if not exe:
        return None, "PATH 里找不到 ffmpeg"
    cmd = [exe, "-hide_banner", "-nostats", "-i", path]
    if t_from is not None:
        cmd += ["-ss", str(t_from)]
    if t_to is not None:
        cmd += ["-to", str(t_to)]
    cmd += ["-af", "ebur128=peak=true", "-f", "null", "-"]
    code, out, err = _run(cmd)
    text = out + err
    if code != 0:
        return None, err.strip()[:200] or "ebur128 运行失败"
    # 只解析末尾 Summary 段: 进度行里也带 I/LRA/TP 的滚动读数, 直接全文正则会命中
    # 第一帧空场的临时值, 而不是整段集成响度
    summary = text.split("Summary:")[-1]
    res = {}
    m = re.search(r"I:\s*(-?[\d.]+)\s*LUFS", summary)
    if m:
        res["lufs"] = float(m.group(1))
    m = re.search(r"LRA:\s*(-?[\d.]+)\s*LU", summary)
    if m:
        res["lra"] = float(m.group(1))
    m = re.search(r"Peak:\s*(-?[\d.]+)\s*dBTP", summary)
    if m:
        res["true_peak"] = float(m.group(1))
    else:
        m = re.search(r"Peak:\s*(-?[\d.]+)\s*dBFS", summary)
        if m:
            res["true_peak"] = float(m.group(1))
    return res, None


def decode_levels(path, t_from, t_to):
    """f32le 按原声道解码, 逐样本扫削波与峰值; 返回 (dict, 错误)

    不要用 -ac 1 混成单声道再扫: 立体声相加会把 0.89 的两声道叠成 1.22,
    凭空造出削波样本; 削波必须按原始声道的解码结果判
    """
    exe = shutil.which("ffmpeg")
    if not exe:
        return None, "PATH 里找不到 ffmpeg"
    cmd = [exe, "-v", "error", "-i", path]
    if t_from is not None:
        cmd += ["-ss", str(t_from)]
    if t_to is not None:
        cmd += ["-to", str(t_to)]
    cmd += ["-f", "f32le", "-"]
    code, raw, err = _run_raw(cmd)
    if code != 0:
        return None, err.strip()[:200] or "解码失败"
    if len(raw) % 4 != 0:
        return None, "解码样本长度不是 4 的倍数, 数据不完整"
    samples = array.array("f")
    samples.frombytes(raw)
    if not samples:
        return None, "解码出 0 个样本"
    peak = 0.0
    clipped = 0
    for s in samples:
        a = abs(s)
        if a > peak:
            peak = a
        if a >= 0.9999:
            clipped += 1
    import math
    peak_dbfs = 20.0 * math.log10(max(peak, 1e-12))
    return {"samples": len(samples), "peak": peak, "peak_dbfs": peak_dbfs,
            "clipped": clipped}, None


def parse_args(argv):
    ap = argparse.ArgumentParser(description="配乐响度/真峰/削波客观验收")
    ap.add_argument("file", nargs="?", default=os.path.join("audio", "score.wav"),
                    help="要检查的音频, 缺省 audio/score.wav")
    ap.add_argument("--from", dest="t_from", type=float, default=None,
                    help="只量从这一秒起")
    ap.add_argument("--to", dest="t_to", type=float, default=None,
                    help="只量到这一秒为止")
    ap.add_argument("--stage", choices=("stem", "final"), default="final",
                    help="验收档位: final 成片闭环后硬门槛 (缺省); stem 混音前, "
                         "响度/真峰出界记待闭环提示, 削波仍硬失败")
    a = ap.parse_args(argv)
    if a.t_from is not None and a.t_to is not None and a.t_to <= a.t_from:
        ap.error("--to 必须大于 --from")
    return a


def main(argv=None):
    a = parse_args(sys.argv[1:] if argv is None else argv)
    if not os.path.exists(a.file):
        print("找不到音频文件: %s" % a.file)
        return 2

    info, err = probe(a.file)
    if err:
        print("环境/输入错误: %s" % err)
        return 2
    print("音频    : %s  %s  %s 声道  %s Hz  %s s"
          % (a.file, info["codec"], info["channels"] or "?",
             info["sample_rate"] or "?",
             ("%.3f" % float(info["duration"])) if info["duration"] else "?"))
    if a.stage == "stem":
        print("口径    : 混音前 stem; 响度/真峰出界记待闭环提示, 削波仍按硬失败")
    else:
        print("口径    : 成片 final; 响度/真峰/削波均按硬门槛")

    loud, err = ebur128(a.file, a.t_from, a.t_to)
    if err:
        print("环境/量测错误: %s" % err)
        return 2
    if "lufs" not in loud:
        print("量测不完整: ebur128 没读出集成响度, 检查音频是否可解码")
        return 2

    levels, err = decode_levels(a.file, a.t_from, a.t_to)
    if err:
        print("环境/量测错误: %s" % err)
        return 2

    lufs = loud["lufs"]
    lra = loud.get("lra")
    tp = loud.get("true_peak")
    print("集成响度: %.2f LUFS  (区间 %.1f 到 %.1f)"
          % (lufs, _vc.LUFS_MIN, _vc.LUFS_MAX))
    if lra is not None:
        print("响度范围: %.2f LU" % lra)
    if tp is not None:
        print("真峰    : %.2f dBTP  (上限 %.1f)" % (tp, _vc.TRUE_PEAK_CEILING))
    print("样本峰值: %.2f dBFS  削波样本 %d / %d"
          % (levels["peak_dbfs"], levels["clipped"], levels["samples"]))

    range_fails = []
    hard_fails = []
    if lufs < _vc.LUFS_MIN or lufs > _vc.LUFS_MAX:
        range_fails.append("集成响度 %.2f LUFS 落在 [%.1f, %.1f] 区间之外"
                           % (lufs, _vc.LUFS_MIN, _vc.LUFS_MAX))
    if tp is not None and tp > _vc.TRUE_PEAK_CEILING:
        range_fails.append("真峰 %.2f dBTP 超过上限 %.1f dBTP"
                           % (tp, _vc.TRUE_PEAK_CEILING))
    elif tp is None:
        hard_fails.append("真峰没量出来 (ebur128 未输出 Peak), 不能放行")
    if levels["clipped"] > 0:
        hard_fails.append("削波: %d 个样本顶到 ±1.0, 先降电平再压限" % levels["clipped"])

    pending = []
    if a.stage == "stem":
        pending = range_fails
        fails = hard_fails
    else:
        fails = range_fails + hard_fails

    if pending:
        print("")
        for f in pending:
            print("[待闭环] %s (stem 档不拦交付, 混音闭环后按 final 复测)" % f)
    if fails:
        print("")
        for f in fails:
            print("[不合格] %s" % f)
        return 1
    if pending:
        print("")
        print("判据通过: 无削波; 响度/真峰出界项待混音闭环后复测")
        return 0
    print("")
    print("判据通过: 响度, 真峰与削波都在门槛内")
    return 0


if __name__ == "__main__":
    sys.exit(main())
