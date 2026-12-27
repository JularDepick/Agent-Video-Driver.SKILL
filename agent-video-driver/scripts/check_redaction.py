# -*- coding: utf-8 -*-
"""
交付反查: 从原始产物的元数据自动推导禁用词, 对目标目录做全文反查

  python scripts/check_redaction.py --meta 原始文档.docx --scan 交付目录
  python scripts/check_redaction.py --meta 原始文档.pptx --scan 交付目录 --report temp/redaction.md
  python scripts/check_redaction.py --words temp/words.json --scan out
  python scripts/check_redaction.py --no-source --scan out

无源素材路线 (纯代码生成, 无外部抽取文档) 用 --no-source: 不推导词表, 只扫交付物自身
残留的邮箱/手机号与归属元数据字段, 报告标注去敏 N/A; 仍有残留时退出 1.

职责边界: 它只做"交付物里是否残留敏感词"的反查, 不做去敏改写; 词表自动推导,
存在交付目录之外, 本脚本与其报告里都不回显任何命中原文, 只写形态, 长度与位置.

覆盖范围:
  文本类   md/txt/html/xml/json/py/csv/srt/vtt/ass/mmd/yaml/yml/js/ps1/bat/env/sh/cmd
  zip 容器 docx/pptx/xlsx/odt/epub/zip: 扫内部 XML/rels/txt 部件
  PDF      解 FlateDecode 流后扫文本
  图片     png 扫 tEXt/zTXt/iTXt 文本块; jpg/jpeg 扫 COM 注释与 EXIF APP1 段
  音频     wav 扫 LIST/INFO 标签; mp3 扫 ID3v2 文本帧与 ID3v1 尾部标签
  视频     mp4/mov/webm: 扫 moov/udta 里的 ASCII 元数据串
  中间件   npz 为代码生成数组包, 零素材路线标 N/A 白名单; 有源路线进未覆盖清单人工确认
其余类型进「未覆盖清单」, 打印并落报告, 不静默跳过; 未覆盖项需人工确认.

词表推导来源 (--meta 给定文件时):
  zip 类 (docx, pptx, xlsx, odt): docProps/core.xml 与 app.xml 的创建者, 修改者, 公司字段
  纯文本类: 全文按行扫描, 提取邮箱与拉丁姓名样式的字符串
词表也可以手工给: --words 指向一个 JSON 数组文件, 跳过推导.

退出码: 0 无命中且无需人工确认; 1 有命中 (即使同时存在未覆盖文件);
2 用法错误或输入缺失; 3 无命中但存在未覆盖文件, 未人工放行.
--allow-uncovered: 人工确认未覆盖清单后放行, 未覆盖清单仍照常打印, 无命中时退出 0.
多编码探测: 文本文件按 utf-8, utf-16, gbk 依次尝试, 谁先成功用谁.
"""
import argparse
import json
import os
import re
import sys
import zipfile
import zlib

TEXT_ENCODINGS = ("utf-8", "utf-16", "gbk")
TEXT_EXTS = (".md", ".txt", ".html", ".htm", ".xml", ".json", ".py", ".csv",
             ".srt", ".vtt", ".ass", ".mmd", ".yaml", ".yml", ".js", ".ps1",
             ".bat", ".cmd", ".env", ".sh")
ZIP_EXTS = (".docx", ".pptx", ".xlsx", ".odt", ".epub", ".zip")
PDF_EXTS = (".pdf",)
IMAGE_EXTS = (".png", ".jpg", ".jpeg")
AUDIO_EXTS = (".wav", ".mp3", ".ogg", ".m4a", ".flac")
NPZ_EXTS = (".npz",)
VIDEO_EXTS = (".mp4", ".mov", ".webm")
SKIP_DIRS = ("__pycache__", ".git")
MAX_HINT = 64


def is_text_path(path):
    return os.path.splitext(path)[1].lower() in TEXT_EXTS


def decode_guess(raw):
    """按多编码依次尝试解码, 全失败退回 utf-8 替换"""
    if raw.startswith(b"\xff\xfe") or raw.startswith(b"\xfe\xff"):
        return raw.decode("utf-16", errors="replace")
    for enc in TEXT_ENCODINGS:
        try:
            return raw.decode(enc)
        except (UnicodeDecodeError, LookupError):
            continue
    return raw.decode("utf-8", errors="replace")


# ----------------------------------------------------------------- 词表推导
def words_from_zip_meta(path):
    """zip 容器里的元数据字段: 创建者, 修改者, 公司, 最后修改者"""
    words = set()
    try:
        with zipfile.ZipFile(path) as z:
            for name in ("docProps/core.xml", "docProps/app.xml"):
                if name not in z.namelist():
                    continue
                xml = z.read(name).decode("utf-8", errors="replace")
                for tag in ("creator", "lastModifiedBy", "Company", "Manager"):
                    for v in re.findall(r"<[^>]*%s[^>]*>([^<]+)</" % tag, xml):
                        v = v.strip()
                        if v:
                            words.add(v)
    except (zipfile.BadZipFile, OSError):
        pass
    return words


EMAIL_RE = re.compile(r"[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}")
# 中国大陆手机号: 无源路线下交付物自身残留的个人标识线索
PHONE_RE = re.compile(r"\b1[3-9]\d{9}\b")
# 拉丁姓名样式: 两到三个首字母大写的词 (避免把普通英文单词整段收进来)
LATIN_NAME_RE = re.compile(r"\b([A-Z][a-z]{2,})\s+([A-Z][a-z]{2,})(?:\s+([A-Z][a-z]{2,}))?\b")
META_KEYS = ("author", "creator", "by", "copyright", "contact")


def words_from_text(path):
    """纯文本素材: 邮箱, 拉丁姓名, 以及显式 meta 行的值"""
    words = set()
    text = decode_guess(open(path, "rb").read())
    for m in EMAIL_RE.finditer(text):
        words.add(m.group(0))
    for m in LATIN_NAME_RE.finditer(text):
        words.add(m.group(0))
    for line in text.splitlines():
        low = line.lower()
        for k in META_KEYS:
            idx = low.find(k + ":")
            if idx >= 0:
                v = line[idx + len(k) + 1:].strip()
                if v:
                    words.add(v)
    return words


def residuals_in_string(text):
    """从一段文本抽邮箱与手机号残留线索"""
    out = [m.group(0) for m in EMAIL_RE.finditer(text)]
    out += [m.group(0) for m in PHONE_RE.finditer(text)]
    return out


def residuals_in_text(path):
    """无源路线: 从单个文本交付物抽邮箱与手机号残留线索"""
    return residuals_in_string(decode_guess(open(path, "rb").read()))


def derive_words(meta):
    """从原始产物推导词表; 返回 (词表, 推导来源说明)"""
    words = set()
    srcs = []
    if os.path.splitext(meta)[1].lower() in ZIP_EXTS:
        words |= words_from_zip_meta(meta)
        srcs.append("zip 元数据")
    if is_text_path(meta):
        words |= words_from_text(meta)
        srcs.append("文本扫描")
    words = {w.strip() for w in words if len(w.strip()) >= 2}
    return sorted(words, key=lambda s: (-len(s), s)), " + ".join(srcs) or "无"


def save_words(words, path):
    parent = os.path.dirname(os.path.abspath(path))
    os.makedirs(parent, exist_ok=True)
    with open(path, "w", encoding="utf-8") as f:
        json.dump(words, f, ensure_ascii=False, indent=2)


def load_words(path):
    with open(path, "r", encoding="utf-8") as f:
        ws = json.load(f)
    if not isinstance(ws, list):
        raise ValueError("词表文件应是 JSON 数组")
    return [str(w) for w in ws if str(w).strip()]


# ----------------------------------------------------------------- 反查
def shape_hint(word):
    """命中词的形态描述, 不回显原文"""
    kinds = []
    if EMAIL_RE.fullmatch(word):
        kinds.append("邮箱")
    if re.fullmatch(r"[A-Za-z][A-Za-z@.\-_ ]*", word):
        kinds.append("拉丁字符串")
    if re.search(r"\d", word):
        kinds.append("含数字")
    if re.search(r"[\u4e00-\u9fff]", word):
        kinds.append("含中文")
    if not kinds:
        kinds.append("字符串")
    return "+".join(kinds)


def hits_in_text(text, words):
    """返回 [(词序号, 行号, 列), ...]; 词表条目按长度降序, 先长后短避免遮蔽"""
    hits = []
    low = text.lower()
    for wi, w in enumerate(words):
        needle = w.lower()
        start = 0
        while True:
            idx = low.find(needle, start)
            if idx < 0:
                break
            line_no = text.count("\n", 0, idx) + 1
            col = idx - (text.rfind("\n", 0, idx) + 1) + 1
            hits.append((wi, line_no, col))
            start = idx + len(needle)
    return hits


def _pdf_text(raw):
    """解 PDF 的 FlateDecode 流, 与未压缩文本拼在一起供扫描"""
    chunks = []
    for m in re.finditer(rb"stream\r?\n(.*?)\r?\nendstream", raw, re.S):
        data = m.group(1)
        try:
            data = zlib.decompress(data)
        except zlib.error:
            pass
        chunks.append(data)
    chunks.append(raw)
    return b"\n".join(chunks)


def _png_text(raw):
    """取 PNG 文本块 (tEXt/zTXt/iTXt) 里的内容"""
    chunks = []
    if raw[:8] != b"\x89PNG\r\n\x1a\n":
        return b""
    pos = 8
    while pos + 12 <= len(raw):
        ln = int.from_bytes(raw[pos:pos + 4], "big")
        ctype = raw[pos + 4:pos + 8]
        data = raw[pos + 8:pos + 8 + ln]
        if ctype == b"tEXt":
            chunks.append(data.split(b"\0", 1)[-1])
        elif ctype == b"zTXt":
            _kw, _, rest = data.partition(b"\0")
            if rest:
                try:
                    chunks.append(zlib.decompress(rest[1:]))
                except zlib.error:
                    pass
        elif ctype == b"iTXt":
            parts = data.split(b"\0")
            if len(parts) >= 5:
                chunks.append(parts[-1])
        pos += 12 + ln
    return b"\n".join(chunks)


def _jpeg_text(raw):
    """JPEG 文本: COM 注释段与 EXIF APP1 段里的字符串; 压缩像素数据不扫"""
    chunks = []
    if raw[:2] != b"\xff\xd8":
        return b""
    pos, n = 2, len(raw)
    while pos + 4 <= n:
        if raw[pos] != 0xFF:
            break
        marker = raw[pos + 1]
        if marker == 0xD9 or 0xD0 <= marker <= 0xD7:
            break
        if marker in (0xD8,):
            pos += 2
            continue
        seglen = int.from_bytes(raw[pos + 2:pos + 4], "big")
        data = raw[pos + 4:pos + 2 + seglen]
        if marker == 0xFE or marker == 0xE1:
            chunks.append(data)
        pos += 2 + seglen
    return b"\n".join(chunks)


def _wav_text(raw):
    """WAV 元数据: LIST/INFO 标签块与常见 INFO 字段"""
    chunks = []
    if raw[:4] != b"RIFF":
        return b""
    pos = 12
    while pos + 8 <= len(raw):
        cid = raw[pos:pos + 4]
        csize = int.from_bytes(raw[pos + 4:pos + 8], "little")
        data = raw[pos + 8:pos + 8 + csize]
        if cid == b"LIST" and data[:4] == b"INFO":
            chunks.append(data)
        elif cid in (b"IART", b"INAM", b"ICOP", b"ICMT", b"ISFT", b"ICRD"):
            chunks.append(data)
        pos += 8 + csize + (csize & 1)
    return b"\n".join(chunks)


def _mp3_text(raw):
    """MP3 元数据: ID3v2 文本帧与 ID3v1 尾部标签"""
    chunks = []
    if raw[:3] == b"ID3":
        size = (((raw[6] & 0x7F) << 21) | ((raw[7] & 0x7F) << 14)
                | ((raw[8] & 0x7F) << 7) | (raw[9] & 0x7F))
        pos, end = 10, 10 + size
        while pos + 10 <= end:
            fid = raw[pos:pos + 4]
            if not fid or fid == b"\x00\x00\x00\x00":
                break
            fsize = int.from_bytes(raw[pos + 4:pos + 8], "big")
            data = raw[pos + 10:pos + 10 + fsize]
            if fid[:1] == b"T" or fid in (b"COMM", b"USLT"):
                chunks.append(data[1:] if data else data)
            pos += 10 + fsize
    if len(raw) >= 128 and raw[-128:-125] == b"TAG":
        tail = raw[-128:]
        chunks += [tail[3:33], tail[33:63], tail[63:93]]
    return b"\n".join(chunks)


def _audio_text(raw, ext):
    return _wav_text(raw) if ext == ".wav" else _mp3_text(raw)


def _video_text(raw):
    """视频元数据: 抽 ASCII 可打印串; 画面与音轨里的文字本就不在元数据反查范围"""
    return b"\n".join(re.findall(rb"[\x20-\x7e]{4,}", raw))


def scan_file(path, words):
    """
    扫单个交付文件, 返回 (hits, category, uncovered_reason)

    category 取 text/zip/pdf/image/audio/video/npz/unknown; unknown 时 hits 为空且
    uncovered_reason 说明为什么没扫, 调用方必须把它列进未覆盖清单.
    """
    ext = os.path.splitext(path)[1].lower()
    try:
        raw = open(path, "rb").read()
    except OSError as e:
        return [], "unknown", "读不了: %s" % e

    if ext in TEXT_EXTS:
        return hits_in_text(decode_guess(raw), words), "text", ""
    if ext in ZIP_EXTS:
        hits = []
        try:
            with zipfile.ZipFile(path) as z:
                for name in z.namelist():
                    if not (name.endswith(".xml") or name.endswith(".rels")
                            or name.endswith(".txt")):
                        continue
                    try:
                        part = z.read(name)
                    except OSError:
                        continue
                    hits += [(wi, ln, col) for wi, ln, col in
                             hits_in_text(decode_guess(part), words)]
        except (zipfile.BadZipFile, OSError) as e:
            return [], "unknown", "zip 容器损坏: %s" % e
        return hits, "zip", ""
    if ext in PDF_EXTS:
        return hits_in_text(decode_guess(_pdf_text(raw)), words), "pdf", ""
    if ext in IMAGE_EXTS:
        text = _png_text(raw) if ext == ".png" else _jpeg_text(raw)
        return hits_in_text(decode_guess(text), words), "image", ""
    if ext in AUDIO_EXTS:
        return hits_in_text(decode_guess(_audio_text(raw, ext)), words), "audio", ""
    if ext in NPZ_EXTS:
        return [], "npz", "代码生成中间件 (npz), 载荷为数组, 未扫文本"
    if ext in VIDEO_EXTS:
        return hits_in_text(decode_guess(_video_text(raw)), words), "video", ""
    return [], "unknown", "扩展名 %s 未实现反查, 需人工确认" % ext


def collect_targets(root):
    """文件或目录下的全部交付文件; 跳过 SKIP_DIRS, 返回路径列表"""
    if os.path.isfile(root):
        return [root]
    out = []
    for dirpath, dirnames, filenames in os.walk(root):
        dirnames[:] = [d for d in dirnames if d not in SKIP_DIRS]
        for name in sorted(filenames):
            out.append(os.path.join(dirpath, name))
    return out


def report(path, words, found, uncovered, note=None):
    lines = ["# 去敏反查报告", ""]
    if note:
        lines += [note, ""]
    lines += ["词表条目数: %d" % len(words),
              "命中文件数: %d" % len(found),
              "未覆盖文件数: %d" % len(uncovered), ""]
    for p, hits in sorted(found.items()):
        lines.append("## %s" % p)
        lines.append("| 词表条目 | 形态 | 长度 | 行 | 列 |")
        lines.append("|:---:|:---:|:---:|:---:|:---:|")
        for wi, ln, col in hits:
            lines.append("| #%d | %s | %d | %d | %d |"
                         % (wi, shape_hint(words[wi]), len(words[wi]), ln, col))
        lines.append("")
    if uncovered:
        lines.append("## 未覆盖清单")
        lines.append("| 文件 | 原因 |")
        lines.append("|:---:|:---:|")
        for p, reason in uncovered:
            lines.append("| %s | %s |" % (p, reason))
        lines.append("")
    lines.append("命中以形态与位置记录, 不回显原文; 处置流程见 references/desensitization.md")
    parent = os.path.dirname(os.path.abspath(path))
    os.makedirs(parent, exist_ok=True)
    with open(path, "w", encoding="utf-8") as f:
        f.write("\n".join(lines) + "\n")


def main(argv=None):
    ap = argparse.ArgumentParser(description="禁用词推导加交付目录反查")
    ap.add_argument("--meta", default=None, help="原始产物路径 (推导词表的来源)")
    ap.add_argument("--words", default=None, help="手工词表 (JSON 数组), 给了就跳过推导")
    ap.add_argument("--no-source", dest="no_source", action="store_true",
                    help="无源素材路线: 不推导词表, 只扫交付物自身残留的邮箱/手机号与归属元数据, 报告标注去敏 N/A")
    ap.add_argument("--save-words", dest="save_words", default=None,
                    help="把推导出的词表存到该路径 (存交付目录之外)")
    ap.add_argument("--scan", required=True, help="要反查的目录或文件")
    ap.add_argument("--report", default=None, help="把命中清单写成 markdown 的路径")
    ap.add_argument("--allow-uncovered", dest="allow_uncovered", action="store_true",
                    help="人工确认未覆盖清单后放行; 不加时存在未覆盖文件退出码为 3")
    a = ap.parse_args(sys.argv[1:] if argv is None else argv)

    if a.no_source and (a.meta or a.words):
        print("--no-source 不能与 --meta 或 --words 同用")
        return 2
    if a.words:
        try:
            words = load_words(a.words)
        except (OSError, ValueError) as e:
            print("词表读不了: %s" % e)
            return 2
        src = "手工词表 %s" % a.words
    elif a.meta:
        if not os.path.exists(a.meta):
            print("找不到原始产物: %s" % a.meta)
            return 2
        words, src = derive_words(a.meta)
    elif a.no_source:
        words = []
        src = "无源素材, 去敏 N/A"
    else:
        print("--meta 与 --words 至少给一个 (无源素材路线加 --no-source)")
        return 2
    if not a.no_source and not words:
        print("词表为空: 从 %s 推导不出禁用词 (%s), 检查素材是否真的带归属信息" % (a.meta, src))
        return 2
    if not os.path.exists(a.scan):
        print("找不到反查目标: %s" % a.scan)
        return 2

    targets = collect_targets(a.scan)
    if a.no_source:
        residuals = set()
        for p in targets:
            ext = os.path.splitext(p)[1].lower()
            if ext in ZIP_EXTS:
                residuals |= words_from_zip_meta(p)
            elif ext in TEXT_EXTS:
                residuals.update(residuals_in_text(p))
            elif ext in AUDIO_EXTS:
                residuals.update(residuals_in_string(
                    decode_guess(_audio_text(open(p, "rb").read(), ext))))
            elif ext in IMAGE_EXTS:
                raw = open(p, "rb").read()
                text = _png_text(raw) if ext == ".png" else _jpeg_text(raw)
                residuals.update(residuals_in_string(decode_guess(text)))
        words = sorted({w.strip() for w in residuals if len(w.strip()) >= 2},
                        key=lambda s: (-len(s), s))
        src = "无源素材, 去敏 N/A; 交付物自身残留线索 %d 条" % len(words)

    if a.save_words:
        save_words(words, a.save_words)
        print("词表已存: %s (%d 条, 来源 %s)" % (a.save_words, len(words), src))
    else:
        print("词表: %d 条 (来源 %s)" % (len(words), src))
    found = {}
    uncovered = []
    n_scanned = 0
    for p in targets:
        hits, category, reason = scan_file(p, words)
        # 零素材路线: npz 中间件标 N/A 白名单; 有源路线仍进未覆盖清单人工确认
        if category == "unknown" or (category == "npz" and not a.no_source):
            uncovered.append((p, reason))
            continue
        n_scanned += 1
        if hits:
            found[p] = hits

    print("反查完成: 已扫描 %d 个文件, 未覆盖 %d 个, 命中 %d 个文件, 共 %d 处"
          % (n_scanned, len(uncovered), len(found),
             sum(len(h) for h in found.values())))
    if uncovered:
        print("未覆盖清单 (需人工确认, 不能按通过放行):")
        for p, reason in uncovered[:20]:
            print("  %s  %s" % (p, reason))
        if len(uncovered) > 20:
            print("  ... 另有 %d 个" % (len(uncovered) - 20))

    note = ("无源素材, 去敏 N/A: 仅扫描交付物自身残留的邮箱/手机号与归属元数据字段"
            if a.no_source else None)
    if a.report:
        report(a.report, words, found, uncovered, note=note)
        print("wrote %s" % a.report)

    if found:
        for p, hits in sorted(found.items()):
            for wi, ln, col in hits[:MAX_HINT]:
                print("  命中: %s:%d:%d  词表#%d  形态=%s  长度=%d"
                      % (p, ln, col, wi, shape_hint(words[wi]), len(words[wi])))
        print("处置流程见 references/desensitization.md: 改掉后重跑, 连续两遍零命中才算通过")
        return 1
    if uncovered and not a.allow_uncovered:
        print("存在未覆盖文件, 需人工确认; 确认后可加 --allow-uncovered 放行")
        return 3
    if uncovered:
        print("反查通过: 未覆盖文件已人工确认放行 (--allow-uncovered), 清单见上")
    elif a.no_source:
        print("反查通过: 无源素材路线去敏 N/A, 交付物自身无邮箱/手机号/归属元数据残留")
    else:
        print("反查通过: 已扫描文件无命中")
    return 0


if __name__ == "__main__":
    sys.exit(main())
