"""Locate objects for print-size review. Source hints cannot establish visible geometry."""

import re

from .displays import FLOATS, _without_captions
from .presentation import LABEL, MATH, _env, _excerpt
from .source import GRAPHIC

RULES = ("figure_layout", "table_layout", "equation_layout", "texttt")
STANDALONE = _env("tabular|tabularx|tabulary|tblr|longtblr|tikzpicture|picture")
SIZE = re.compile(
    r"\\(?:tiny|scriptsize|footnotesize|small|normalsize|large|Large|LARGE|huge|Huge)\b"
    r"|\\fontsize\s*\{[^{}]+\}"
)
SCALE = re.compile(r"\\(?:resizebox|scalebox|adjustbox)\b|\\begin\s*\{adjustbox\}")
WIDTH = re.compile(r"(?:width|scale)\s*=\s*[^,\]\n]+")
INNER = _env("array|[pbBvV]?matrix|smallmatrix|[dr]?cases|subarray")
TT = re.compile(r"\\texttt\b\s*(\{(?:\\[{}]|[^{}]|\{[^{}]*\})*\})?")
CMID = re.compile(r"\\cmidrule(?:\s*\[[^]]*\])?(?:\s*\([^)]*\))?\s*\{([^{}]*)\}")


def _objects(text):
    """Prefer the enclosing float over its tabular, TikZ or panel graphics."""
    for pattern in (FLOATS, STANDALONE, GRAPHIC):
        for m in pattern.finditer(text):
            if pattern is GRAPHIC:
                yield m.start(), "includegraphics", m[0]
            else:
                yield m.start(), m["env"], m["body"]
        text = pattern.sub(lambda m: " " * len(m[0]), text)


def _header_note(content):
    spans = CMID.findall(content)
    if not spans:
        return "检查分组是否宜用 cmidrule"
    note = "核对 cmidrule 列范围 " + ", ".join(spans)
    # A new header row or a new cmidrule layer can legitimately reuse columns.
    for layer in re.split(r"\\\\|\\morecmidrules\b|\\(?:end|begin)\b", content):
        ranges = []
        for span in CMID.findall(layer):
            if pair := re.fullmatch(r"\s*(\d+)\s*-\s*(\d+)\s*", span):
                a, b = map(int, pair.groups())
                if not 1 <= a <= b:
                    return note + f"，列范围异常 {span}"
                if any(a <= right and left <= b for left, right in ranges):
                    return note + "，同层分组线疑似重叠"
                ranges.append((a, b))
    return note


def _math_notes(m):
    env = m["env"] or "displaymath"
    expr = INNER.sub("M", LABEL.sub("", m[m.lastgroup]))
    rows = [s for s in re.split(r"\\\\\*?(?:\s*\[[^]]*\])?", expr) if s.strip()]
    notes = []
    numbered = env != "displaymath" and not env.endswith("*")
    if re.search(r"\\tag\b", expr) or (
        numbered and any(not re.search(r"\\(?:notag|nonumber)\b", row) for row in rows)
    ):
        notes.append("核对编号留位及是否掉行")
    if len(rows) > 1:
        missing = [str(i) for i, row in enumerate(rows, 1) if not re.search(r"(?<!\\)&", row)]
        if missing:
            notes.append(f"第 {','.join(missing)} 行未见 &，检查是否宜用 align 在算子处对齐")
        elif re.search(r"(?:[=<>]|\\(?:leq?|geq?|approx|equiv))\s*&", expr):
            notes.append("关系符后出现 &，检查是否应将对齐点移到关系符前")
        else:
            notes.append("核对各行算子对齐")
        for i, row in enumerate(rows[:-1], 1):
            end = re.sub(r"\\(?:nonumber|notag)\b", "", row).rstrip()
            if re.search(r"(?:[=+\-*/_^({]|\\(?:times|cdot|frac|sum|int|left))$", end):
                notes.append(f"第 {i} 行末疑似拆项「{end[-24:]}」")
        notes.append("逐处核对换行两侧的完整数学项")
    return notes


def check(src):
    items = {key: [] for key in RULES}
    fonts = set()
    for pos, env, body in _objects(src.body):
        labels = ", ".join(LABEL.findall(body))
        where = f"{src.loc(src.begin + pos)} {env} {labels}".rstrip()
        if "table" in env or env.startswith(("tabular", "tblr", "longtblr")):
            content = _without_captions(body)
            prefix = re.split(r"\\begin\s*\{(?:tabular|tblr)", content, 1)[0]
            if env.startswith(("tabular", "longtable", "tblr", "longtblr")):
                prefix = ""
            font = "、".join(dict.fromkeys(SIZE.findall(prefix))) or "未见表前字号"
            fonts.add(font)
            local = "，表内另有字号命令" if SIZE.search(content[len(prefix) :]) else ""
            scale = "，存在缩放，核对实际字号" if SCALE.search(content) else ""
            items["table_layout"].append(f"{where} 核对表体字号和左右边界（{font}{local}{scale}）")
            if re.search(r"\\(?:multicolumn|multirow|cmidrule|cline)\b", content):
                items["table_layout"].append(f"{where} {_header_note(content)}")
        else:
            widths = ", ".join(WIDTH.findall(body))
            hint = "结果图核对可见左右边界，流程图核对长方形轮廓和留白"
            items["figure_layout"].append(f"{where} {hint} {_excerpt(widths)}".rstrip())
    if len(fonts) > 1:
        items["table_layout"].append(
            "全文表格字号声明有差异，对照正文和附录实际字号：" + " / ".join(sorted(fonts))
        )

    for m in MATH.finditer(src.body):
        if m.lastgroup in ("dollar", "paren"):
            continue
        notes = _math_notes(m)
        if notes:
            where = src.loc(src.begin + m.start())
            items["equation_layout"].append(f"{where} {'，'.join(notes)} · {_excerpt(m[0])}")
    for m in TT.finditer(src.body):
        sample = m[1] or src.body[m.end() : m.end() + 56]
        hint = "含连续长串" if re.search(r"[^\s{}]{20,}", sample) else "核对断行"
        items["texttt"].append(
            f"{src.loc(src.begin + m.start())} {hint} · \\texttt{_excerpt(sample, 56)}"
        )

    return {
        key: ("review", f"共 {len(details)} 项，按成稿页码逐项复核。", details)
        if details
        else ("na", "未识别适用对象。", [])
        for key, details in items.items()
    }
