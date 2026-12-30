"""Offline checks for existing compiler artifacts, without running untrusted TeX."""

import re


def check(src, pdf, log, assets):
    unavailable = list(assets)
    errors = []
    if not src.full:
        unavailable.append("请传入包含正文入口的 main.tex。")
    for p in (pdf, log):
        if not p.is_file():
            unavailable.append(f"未找到 {p.name}")
        elif p.stat().st_mtime_ns < max(x.stat().st_mtime_ns for x in src.inputs):
            unavailable.append(f"{p.name} 早于源码、插图或书目，请重新编译。")
    pages = None
    if pdf.is_file():
        try:
            import pymupdf

            with pymupdf.open(pdf) as doc:
                if not doc.is_pdf or doc.needs_pass or not doc.page_count or doc.is_repaired:
                    errors.append("PDF 已损坏、受密码保护或为空。")
                pages = doc.page_count
        except ImportError:
            unavailable.append("核对 PDF 需要本地 PyMuPDF。")
        except (ValueError, RuntimeError, OSError):
            errors.append("无法读取 PDF。")
    if log.is_file():
        text = log.read_text(encoding="utf-8", errors="replace")
        done = re.search(
            r"Output written on\s+(.+?)\s+\((\d+)\s+pages?,\s*([\d,]+)\s+bytes\)",
            text.replace("\n", " "),
        )
        if not done:
            unavailable.append("日志中没有生成 PDF 的完成记录。")
        elif pages is not None and int(done[2]) != pages:
            unavailable.append("PDF 页数与日志不一致。")
        elif pdf.is_file() and int(done[3].replace(",", "")) != pdf.stat().st_size:
            unavailable.append("日志所记 PDF 字节数与成稿不符。")
        for n, line in enumerate(text.splitlines(), 1):
            if re.search(
                r"^! |Fatal error|Overfull \\[hv]box|Missing character:|multiply defined|"
                r"undefined (?:citations?|references?)|(?:Citation|Reference).*undefined|"
                r"There were .*undefined|Rerun to get cross-references right|Please \(re\)run Biber",
                line,
                re.I,
            ):
                errors.append(f"{log.name}:{n} {line[:200]}")
    if errors or unavailable:
        return (
            "fail" if errors else "missing",
            f"{len(errors)} 个编译问题，{len(unavailable)} 项构建证据待补。",
            errors + unavailable,
        )
    return (
        "pass",
        "已核对日志、PDF 页数、字节数和修改时间，未发现未解析引用或溢出。",
        [pdf.name, log.name],
    )


def page_reference(pdf):
    if not pdf.is_file():
        return None
    try:
        import pymupdf

        with pymupdf.open(pdf) as doc:
            for i, page in enumerate(doc, 1):
                if re.search(r"(?im)^\s*(?:Fig(?:ure)?\.?\s*1\b|图\s*1(?!\d))", page.get_text()):
                    return f"PDF 第 {i} 页首图候选，请打开原页检查图像、公式和文字。"
    except (ImportError, RuntimeError, ValueError, OSError):
        return None
    return None
