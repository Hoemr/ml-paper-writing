"""Candidate layout problems from the PDF text layer and rendered whitespace."""

from __future__ import annotations

import re
from collections import Counter
from dataclasses import dataclass
from pathlib import Path
from statistics import median


@dataclass
class Line:
    left: float
    right: float
    y: float  # baseline, in points from the top
    size: float
    text: str
    bold: bool
    caption: bool


def _lines(page, fitz):
    rows, math = [], []
    for block in page.get_text("dict", flags=fitz.TEXTFLAGS_TEXT)["blocks"]:
        caption = False
        last = None
        for line in block["lines"]:
            if line["dir"][0] < 0.99:
                continue
            spans = line["spans"]
            text = "".join(s["text"] for s in spans).strip()
            if re.match(r"^(?:Figure|Fig\.|Table|图|表)\s*\d+[.:：](?:\s|$)", text, re.I):
                caption = True
            span = max(spans, key=lambda s: len(s["text"]))
            y = span["origin"][1]
            if not 0.045 * page.rect.height < y < 0.95 * page.rect.height:
                continue
            x, _, right, _ = line["bbox"]
            # Keep math positions even when the symbols are split into glyphs.
            if re.search(r"[=∑∫∏≤≥≈]", text) or re.search(r"CMMI|CMEX|CMSY|Math", span["font"], re.I):
                math.append((x, y))
            if not re.search(r"[^\W\d_]{2}", text):
                continue
            # A bold run-in heading and its next words may have separate boxes.
            if last and abs(y - last.y) < 1 and 0 <= x - last.right < 1.5 * span["size"]:
                last.text += " " + text
                last.right = right
                last.bold = False
                continue
            last = Line(x, right, y, span["size"], text, all(s["flags"] & 16 for s in spans), caption)
            rows.append(last)
    return rows, math


def _columns(lines, width, size, previous):
    # Infer margins from long prose lines, not the bounding boxes of floats.
    anchors = [
        l
        for l in lines
        if abs(l.size - size) < 0.08 * size
        and l.right - l.left > 0.19 * width
        and not (l.bold or l.caption)
    ]
    left = [l for l in anchors if l.left < 0.33 * width]
    right = [l for l in anchors if 0.44 * width < l.left < 0.68 * width]
    if not left and not previous:
        return
    groups = [("单栏", left)]
    if right and sum(l.right < 0.55 * width for l in left) > len(left) / 2:
        groups = [("左栏", [l for l in left if l.right < 0.55 * width]), ("右栏", right)]
    bounds = []
    for name, group in groups:
        if group:
            x = Counter(round(l.left) for l in group).most_common(1)[0][0]
            ends = sorted(l.right for l in group)
            bounds.append((name, x, ends[int(0.9 * len(ends))]))
    # A nearly empty page may not contain even one full-width line.
    for name, x, end in bounds or previous:
        rows = sorted(
            (
                l
                for l in lines
                if abs(l.left - x) < 2.2 * size
                and l.right < end + 2 * size
                and (l.caption or l.size >= 0.93 * size)
            ),
            key=lambda l: l.y,
        )
        if rows:
            steps = [b.y - a.y for a, b in zip(rows, rows[1:]) if 0.95 * size < b.y - a.y < 1.65 * size]
            yield name, x, end, rows, median(steps) if steps else 1.2 * size


def _blank(page, fitz, x, end, a, b, step):
    # Only rasterize suspicious intervals. Printed equations and figures can
    # occupy a large gap in the filtered text layer.
    margin = 0.05 * (end - x)
    clip = (x + margin, a + 0.33 * step, end - margin, b - 0.8 * step)
    pix = page.get_pixmap(clip=clip, colorspace=fitz.csGRAY, annots=False)
    pixels = pix.samples
    if not pixels or min(pixels) < 85:
        return False
    inked = sum(min(pixels[i : i + pix.width]) < 220 for i in range(0, len(pixels), pix.width))
    return inked < 0.4 * pix.height


def _scan(doc, fitz, config, target_low):
    pages = [_lines(page, fitz) for page in doc]
    sizes = Counter()
    edges = Counter()
    for page, (lines, _) in zip(doc, pages):
        edges.update({l.text for l in lines if not 0.085 < l.y / page.rect.height < 0.92})
        for line in lines:
            if not (line.bold or line.caption):
                sizes[round(line.size)] += len(line.text)
    if not sizes:
        return None
    size = sizes.most_common(1)[0][0]
    findings = {"tails": [], "isolates": [], "spacing": []}
    tails = config.get("tails", {})
    limit = config.get("isolates", {}).get("overflow_lines", 3)
    gap = config.get("spacing", {}).get("gap_lines", 3.0)
    short_ratio = tails.get("short_ratio", 0.30)
    max_words = tails.get("max_words", 2)
    refs = False
    prior = None
    orphan = ""
    bounds = []
    count = 0
    for page, (lines, math) in zip(doc, pages):
        height = page.rect.height
        lines = [l for l in lines if edges[l.text] < 2 or 0.085 < l.y / height < 0.92]
        columns = list(_columns(lines, page.rect.width, size, bounds))
        bounds = [col[:3] for col in columns]
        for name, x, end, rows, step in columns:
            where = f"第 {page.number + 1} 页{name}"
            width = end - x
            body = []
            previous = None
            for i, l in enumerate(rows):
                if re.fullmatch(r"(?:\d+\.?\s*)?(?:references|bibliography|参考文献)", l.text, re.I):
                    refs = True
                if (
                    refs
                    and (l.bold or l.size > 1.08 * size)
                    and re.match(r"^(?:Appendix|[A-Z]\.|附录)", l.text)
                ):
                    refs = False
                if refs:
                    continue
                # Larger section headings have additional vertical padding.
                if (
                    previous
                    and l.y - previous.y >= (gap + (l.size > 1.1 * size)) * step
                    and _blank(page, fitz, x, end, previous.y, l.y, step)
                ):
                    distance = l.y - previous.y
                    findings["spacing"].append(
                        f"{where}基线间距 {distance:.1f} pt（{distance / step:.1f} 行距），"
                        f"「{previous.text[-18:]}」至「{l.text[:18]}」"
                    )
                previous = l
                if l.caption or l.bold or l.size > 1.09 * size or l.text.isupper():
                    continue
                if re.match(r"^(?:[A-Z]|\d+)(?:\.\d+)*\.\s+[A-Z]", l.text):
                    continue
                ratio = (l.right - l.left) / width
                words = len(l.text.split())
                short = ratio < short_ratio or (words <= max_words and ratio < target_low)
                if short and not re.search(r"[=<>∑∫]", l.text):
                    # A display can follow an unfinished phrase without punctuation.
                    next_y = rows[i + 1].y if i + 1 < len(rows) else height
                    terminal = re.search(r"[.?!。！？][”’\])]*$", l.text)
                    before_math = not terminal and any(
                        x + size < mx < end
                        and 0.65 * step < my - l.y < 3 * step
                        and my < next_y - 0.5 * step
                        for mx, my in math
                    )
                    if terminal or before_math or l.text.endswith((",", ":", ";")):
                        kind = "公式前短尾" if before_math else "段尾短行"
                        findings["tails"].append(
                            f"{where}{kind}候选，占栏宽 {ratio:.0%}，距页顶 {l.y:.0f} pt「{l.text[:42]}」"
                        )
                body.append(l)
            if not body:
                prior, orphan = None, ""
                continue
            count += len(body)
            first = body[0]
            # Test continuation in reading order, including below top floats.
            sparse = len(body) <= limit and body[-1].y < 0.35 * height
            separate = len(body) == 1 or body[1].y - first.y > 1.35 * step
            continuation = prior and (
                first.text[0].islower() or not prior.text.endswith((".", "。", "!", "?"))
            )
            if prior and sparse:
                findings["isolates"].append(
                    f"{where}疑似溢出 {len(body)} 行，末行距页底 {height - body[-1].y:.0f} pt「{body[-1].text[:32]}」"
                )
            elif continuation and separate and first.text.endswith((".", "。", "!", "?")):
                findings["isolates"].append(
                    f"{where}顶部疑似续段孤行，距页顶 {first.y:.0f} pt「{first.text[:32]}」"
                )
            if orphan and continuation:
                findings["isolates"].append(orphan)
            last = body[-1]
            prior = None if refs else last
            orphan = ""
            if (
                len(body) > 1
                and last.y > 0.75 * height
                and last.y - body[-2].y > 1.35 * step
                and last.right > end - 2 * size
                and not last.text.endswith((".", "。", "!", "?"))
            ):
                orphan = f"{where}底部疑似段首孤行，距页底 {height - last.y:.0f} pt「{last.text[:32]}」"
    return (findings, count) if count else None


def check(pdf: Path | None, config: dict) -> dict:
    """Return independent candidates. A clean scan is not visual approval."""

    def unavailable(status, message):
        return {key: (status, message, []) for key in ("tails", "isolates", "spacing")}

    if not pdf or not pdf.is_file():
        return unavailable("missing", "缺少可读取的 PDF，未检查版面。")
    try:
        import pymupdf as fitz
    except ImportError:
        return unavailable("missing", "当前 Python 缺少 PyMuPDF，未检查版面。")
    low, high = config.get("tails", {}).get("target", (0.60, 0.85))
    try:
        with fitz.open(pdf) as doc:
            if doc.needs_pass:
                return unavailable("missing", "PDF 已加密，无法读取版面。")
            report = _scan(doc, fitz, config, low)
    except (OSError, RuntimeError, ValueError) as error:
        return unavailable("missing", f"PDF 读取失败（{type(error).__name__}）。")
    if report is None:
        return unavailable("missing", "未识别到可分析的正文行，请人工核对 PDF。")
    findings, count = report
    names = {
        "tails": f"短尾（建议末行占栏宽 {low:.0%}–{high:.0%}）",
        "isolates": "孤行或溢出",
        "spacing": "异常间距",
    }
    return {
        key: (
            "review" if details else "pass",
            f"扫描约 {count} 行正文，发现 {len(details)} 处{names[key]}候选，请人工看图复核。",
            details,
        )
        for key, details in findings.items()
    }
