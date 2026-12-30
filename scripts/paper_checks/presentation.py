"""Source-level prompts for human review of mathematical notation and displays."""

import re
from decimal import Decimal

from audit_pseudocode import split_steps, strip_latex


def _excerpt(text, width=125):
    compact = " ".join(text.split())
    return compact if len(compact) <= width else compact[:width] + "…"


def _env(names):
    return re.compile(
        r"\\begin\s*\{(?P<env>(?:" + names + r")\*?)\}(?P<body>.*?)\\end\s*\{(?P=env)\}", re.S
    )


def _caption(body):
    start = re.search(r"\\caption\*?\s*(?:\[[^]]*\]\s*)?\{", body)
    if not start:
        return ""
    depth = 1
    for token in re.finditer(r"(?<!\\)[{}]", body[start.end() :]):
        depth += 1 if token[0] == "{" else -1
        if not depth:
            return body[start.end() : start.end() + token.start()]
    return ""


LABEL = re.compile(r"\\label\s*\{([^{}]+)\}")
DISPLAY = _env("equation|align|alignat|flalign|gather|multline|displaymath|eqnarray")
MATH = re.compile(
    DISPLAY.pattern + r"|\\\[(?P<bracket>.*?)\\\]|(?<!\\)\$\$(?P<double>.*?)\$\$"
    r"|\\\((?P<paren>.*?)\\\)|(?<!\\)\$(?P<dollar>.*?)(?<!\\)\$",
    re.S,
)


def _equations(text, spans, loc, cfg):
    refs = set()
    for labels in re.findall(
        r"\\(?:[Cc]ref|ref|eqref|autoref|[Cc]pageref|[Cc]refrange)\*?\s*\{([^{}]+)\}", text
    ):
        refs.update(label.strip() for label in labels.split(","))
    refs.update(re.findall(r"\\[Cc]refrange\s*\{[^{}]+\}\s*\{([^{}]+)\}", text))
    details = []
    count = 0
    for m in spans:
        if m.lastgroup in ("dollar", "paren"):
            continue
        count += 1
        expr = LABEL.sub("", m[m.lastgroup])
        if (
            refs.intersection(LABEL.findall(m[0]))
            or r"\\" in expr
            or len(re.sub(r"\s", "", expr)) > cfg.get("max_chars", 45)
        ):
            continue
        details.append(
            f"{loc(m.start())} 未见显式引用，请判断是否为核心公式或可改为行内式。{_excerpt(m[0])}"
        )
    if not count:
        return "na", "未发现独立公式。", []
    return (
        "review",
        f"共 {count} 处独立公式，{len(details)} 处短式待核，核心性需结合正文判断。",
        details,
    )


# Keep source offsets intact when masking labels, text runs and formatting.
SKIP = re.compile(
    r"\\\\|"
    r"\\(?:label|tag|(?:[Cc]|eq)?ref|text\w*|operatorname|begin|end|hspace|color)\*?"
    r"\s*(?:\[[^]]*\]\s*)?\{[^{}]*\}|"
    r"\\(?:left|right|big[glr]*|quad|qquad|displaystyle|textstyle|notag|nonumber|"
    r"frac|dfrac|tfrac|sqrt|sum|prod|int|iint|lim|log|ln|exp|sin|cos|tan|tanh|min|max|"
    r"argmin|argmax|sup|inf|det|Pr|times|cdot|dots|ldots|cdots|pm|mp|in|notin|subseteq|"
    r"subset|cup|cap|leq?|geq?|neq?|equiv|approx|sim|propto|to|mapsto|gets|leftarrow|"
    r"cong|substack|setminus|rm|lfloor|rfloor|deg|varnothing|emptyset|mathbf(?=\s*\{[0-9.+-])|"
    r"rightarrow|Rightarrow|mid|vert|lvert|rvert|lVert|rVert|top|infty|partial|forall|exists)(?![A-Za-z])"
)
TOKEN = re.compile(
    r"(?:\\(?:mathbf|mathrm|mathcal|mathbb|mathsf|boldsymbol|bm|hat|widehat|bar|tilde|vec)"
    r"\s*(?:\{(?:\\?[a-zA-Z]+)\}|\\[a-zA-Z]+|[a-zA-Z])|\\[a-zA-Z]+|[A-Za-z])"
    r"(?:_(?:\{(?:\\?[a-zA-Z0-9]+)\}|\\[a-zA-Z]+|[a-zA-Z0-9]))?"
)


def _symbols(text, spans, loc, cfg):
    ignored = set(cfg.get("ignore", []))
    first, definitions = {}, {}
    for m in spans:
        group = m.lastgroup
        math = SKIP.sub(lambda x: " " * len(x[0]), m[group])
        for token in TOKEN.finditer(math):
            name = re.sub(r"_\{(\\[A-Za-z]+|[A-Za-z0-9])\}$", r"_\1", token[0])
            if name in ignored or token[0] in ignored:
                continue
            pos = m.start(group) + token.start()
            end = m.start(group) + token.end()
            first.setdefault(name, pos)
            if re.search(
                r"(?:\b(?:let|define|where|denote|write|set)\s*|记|令|设)(?:\\\(|\$)?\s*$",
                text[max(0, pos - 30) : pos],
                re.I,
            ) or re.match(
                r"\s*(?::=|=|\\coloneqq|\\triangleq|(?:\$|\\\))\s*(?:denotes?\b|is\b|表示|为))",
                text[end : end + 25],
            ):
                definitions.setdefault(name, []).append(pos)
    if not first:
        return "na", "未识别到待核数学符号。", []
    details = []
    for name, pos in first.items():
        line = (
            f"{loc(pos)} 符号 {name} 首见，请核对释义。{_excerpt(text[max(0, pos - 45) : pos + 73])}"
        )
        later = [p for p in definitions.get(name, []) if p != pos]
        if later:
            other = later[0]
            line += f" 另有 {len(later)} 处定义或赋值候选，核对是否同义。{loc(other)} "
            line += _excerpt(text[max(0, other - 45) : other + 73])
        details.append(line)
    return "review", f"识别到 {len(first)} 个符号候选，请核对首次说明、下标含义及跨段冲突。", details


def _algorithm(text, loc, cfg):
    details = []
    for m in _env("algorithm|algorithmic|algorithm2e|pseudocode").finditer(text):
        body = m["body"]
        steps = [rest for kind, _, rest in split_steps(body) if kind != "term"]
        words = cfg.get("max_words", 12)
        budget = cfg.get("budget", 20)
        hints = []
        if m["env"].endswith("*") or r"\textwidth" in body:
            hints.append("星号环境或正文总宽设置可能跨栏")
        if steps:
            hints.append(f"识别到 {len(steps)} 个步骤或控制行")
            if len(steps) > budget:
                hints.append(f"超过 {budget} 行参考长度")
            for i, step in enumerate(steps, 1):
                if len(strip_latex(step).split()) > words or re.search(
                    r"[A-Za-z]\.\s*$|\\(?:emph|textit)\b", step
                ):
                    hints.append(f"第 {i} 行检查长句或强调格式 {_excerpt(step, 70)}")
        else:
            hints.append("未能逐行识别操作")
        if not re.search(r"\$|\\\(|\\\[|\\(?:gets|leftarrow)\b", body):
            hints.append("未见显式数学表达")
        details.append(f"{loc(m.start())} {m['env']}，{'，'.join(hints)}。{_excerpt(body)}")
    if not details:
        return "na", "未发现伪代码环境。", []
    return "review", f"共 {len(details)} 处伪代码，请核对单栏排版、数学记号和每行操作。", details


MARKS = {
    "粗体": r"\\(?:textbf|bfseries|mathbf|boldsymbol|bm|bf)\b",
    "下划线": r"\\(?:underline|uline|ul|underbar)\b",
}
METHOD_HEADER = r"(?:method|model|estimator|baseline|weight source|方法|模型)"
NUMBER = r"[+-]?(?:\d+(?:\.\d*)?|\.\d+)(?:[eE][+-]?\d+)?"


def _value(cell):
    # A mark on the uncertainty alone does not style the estimate.
    main = re.split(r"\\pm(?![A-Za-z])|±", cell)[0]
    marks = [name for name, pattern in MARKS.items() if re.search(pattern, main)]
    plain = re.sub("|".join(MARKS.values()), "", cell)
    plain = re.sub(r"\\pm(?![A-Za-z])", "±", plain)
    plain = re.sub(r"[{}$]|\\(?:[,!()]|num\b)", "", plain).strip()
    match = re.fullmatch(r"(" + NUMBER + r")(\\?%)?(?:\s*±\s*" + NUMBER + r"(?:\\?%)?)?", plain)
    if match:
        return Decimal(match[1]), bool(match[2]), marks


def _rankings(body, directions):
    """Return proven violations and evidence for a single declared comparison set."""
    if (
        not isinstance(directions, list)
        or not directions
        or any(d not in ("min", "max", "skip") for d in directions)
        or set(directions) == {"skip"}
    ):
        return False, ["指标方向应按方法列后的顺序给出 min、max 或 skip，至少保留一个指标。"]
    uncertain = False, ["多级表头、分组、列数或数值格式不明确，未自动排名，请逐组核对。"]
    if (
        re.search(
            r"\\(?:multicolumn|multirow|cmidrule|cline|addlinespace|specialrule|sisetup|"
            r"rowstyle|columncolor|newcolumntype|input|resizebox)\b|"
            r"\\begin\s*\{tabular(?:x|\*)?\}\s*(?!\s*\{[lrc| ]+\})|"
            r"(?i:\boracle\b|\bground truth\b|\b(?:upper|lower) bound\b|理想参照|真值)",
            body,
        )
        or len(re.findall(r"\\begin\s*\{tabular", body)) > 1
    ):
        return uncertain
    body = re.sub(r"\\(?:bottomrule|end\{tabular\})\s*$", "", body)
    data = {}
    for i, row in enumerate(r for r in body.split(r"\\") if "&" in r):
        if data and re.search(r"\\(?:midrule|hline|toprule|bottomrule)\b", row):
            return uncertain
        name, *cells = re.split(r"(?<!\\)&", row)
        if len(cells) != len(directions):
            return uncertain
        values = [_value(c) if d != "skip" else None for c, d in zip(cells, directions)]
        if i == 0 and not any(values):
            if re.search(METHOD_HEADER + r"\s*$", name, re.I):
                continue
            if not re.search(r"\d|\\[a-zA-Z]+", "".join(cells)) and not re.search(
                r"\\[a-zA-Z]+$", name.strip()
            ):
                continue
        name = re.sub(
            r"\\(?:midrule|hline|toprule)\b|\\rowcolor(?:\[[^]]*\])?\{[^{}]*\}", "", name
        ).strip()
        if (
            not name
            or name in data
            or any(v is None and d != "skip" for v, d in zip(values, directions))
        ):
            return uncertain
        data[name] = values
    if len(data) < 2:
        return uncertain
    invalid, notes = False, []
    for j, direction in enumerate(directions):
        if direction == "skip":
            continue
        column = [values[j] for values in data.values()]
        if len({v[1] for v in column}) > 1:
            notes.append(f"第 {j + 1} 个指标的百分号不一致，请手动核对单位及排名。")
            continue
        ranks = sorted({v[0] for v in column}, reverse=direction == "max")[:2]
        tied = any(sum(value == rank for value, _, _ in column) > 1 for rank in ranks)
        evidence = []
        for name, (value, percent, marks) in zip(data, column):
            if value == ranks[0]:
                rank, expected = "最佳", ["粗体"]
            elif value in ranks:
                rank, expected = "次佳", ["下划线"]
            elif marks:
                rank, expected = "其他", []
            else:
                continue
            flag = ""
            if marks != expected:
                if tied:
                    flag = "，并列标记待核"
                else:
                    invalid = True
                    flag = "，应为" + ("及".join(expected) or "无标记")
            evidence.append(
                f"{rank} {_excerpt(name, 48)}={value}{'%' if percent else ''}"
                f"（实际{'及'.join(marks) or '无标记'}{flag}）"
            )
        suffix = "。显示值并列，请核对未舍入主值和并列规则。" if tied else ""
        notes.append(f"第 {j + 1} 个指标（{direction}）排名候选，" + "，".join(evidence) + suffix)
    return invalid, notes


def _tables(text, loc, cfg):
    wanted = set(cfg.get("main_labels", []))
    directions = cfg.get("directions", {})
    ours = cfg.get("ours", [])
    details, found, invalid = [], set(), False
    for m in _env("table|sidewaystable|longtable|wraptable").finditer(text):
        body = m["body"]
        labels = LABEL.findall(body)
        caption = _caption(body)
        explicit = wanted.union(directions).intersection(labels)
        if wanted and not explicit:
            continue
        found.update(explicit)
        cells = body.replace(caption, "", 1)
        rows = [
            row for row in cells.split(r"\\") if "&" in row and re.search(r"\d", row.split("&", 1)[1])
        ]
        title = " ".join(labels + [caption])
        own_rows = [
            r
            for r in rows
            if any(re.search(r"(?<!\w)" + re.escape(name) + r"(?!\w)", r, re.I) for name in ours)
        ]
        primary = re.search(r"(?<![a-z])main(?:[ _:-]?results?)?(?![a-z])|主结果", title, re.I)
        comparison = re.search(METHOD_HEADER + r"\s*&", cells, re.I)
        if not (explicit or primary or own_rows or (len(rows) >= 2 and comparison)):
            continue
        hints = []
        for label, pattern in MARKS.items():
            count = sum(bool(re.search(pattern, row.split("&", 1)[1])) for row in rows)
            hints.append(f"{label}标记涉及 {count} 行" if count else f"未见数值行{label}标记")
        if not own_rows:
            hints.append("未识别自有方法行" if ours else "未指定自有方法标识")
        for row in own_rows:
            shade = re.search(r"\\(?:rowcolor|cellcolor|colorbox)(?:\[[^]]+\])?\s*\{[^{}]*\}", row)
            color = f"检查浅色范围 {shade[0]}" if shade else "未见浅色标记"
            hints.append(f"自有方法{color} {_excerpt(row, 95)}")
        role = "指定主表" if explicit else "主结果表候选"
        details.append(f"{loc(m.start())} {role} {_excerpt(title or body, 95)}。{'，'.join(hints)}。")
        for label in sorted(explicit.intersection(directions)):
            wrong, notes = _rankings(cells, directions[label])
            invalid |= wrong
            for note in notes:
                details.append(f"{loc(m.start())} {label} {note}")
    absent = sorted(wanted.union(directions) - found)
    if absent:
        details.append(f"{loc(0)} 未定位配置中的主表标签 {', '.join(absent)}。")
    if invalid:
        return (
            "fail",
            "可比列有确定的排名标记错误。请修正最佳粗体、次佳下划线及其余行的误标。",
            details,
        )
    if absent:
        return "missing", "部分指定主表未定位，请核对标签与输入范围。", details
    if not details:
        return "na", "未识别主结果表候选，普通表不按主表检查。", []
    return (
        "review",
        "请确认主表范围、指标方向、并列名次、最佳粗体、次佳下划线和自有方法浅色。",
        details,
    )


def _figure(text, loc):
    figures = list(_env("figure|wrapfigure|teaserfigure|sidewaysfigure").finditer(text))
    fig = next(
        (f for f in figures if re.search(r"\\caption\s*[\[{]", f["body"])),
        figures[0] if figures else None,
    )
    graphic = re.compile(
        r"\\includegraphics\*?\s*(?:\[[^]]*\]\s*)?\{([^{}]+)\}|\\begin\{(?:tikzpicture|picture)\}"
    )
    if not fig:
        resource = graphic.search(text)
        if not resource:
            return "na", "未发现图形环境或图形资源。", []
        return (
            "review",
            "图形未放入常规浮动环境，请定位第一张编号图。",
            [f"{loc(resource.start())} 首个图形资源 {_excerpt(resource[0])}"],
        )
    caption = _caption(fig["body"])
    details = [
        f"{loc(fig.start())} 首图候选，图注 {_excerpt(caption, 680) if caption else '未识别'}。"
    ]
    for r in graphic.finditer(fig["body"]):
        details.append(f"{loc(fig.start('body') + r.start())} 图形资源 {r[1] or r[0]}")
    if len(details) == 1:
        details.append(
            f"{loc(fig.start())} 未识别常用图形命令，核对自定义宏。{_excerpt(fig['body'])}"
        )
    return "review", "请核对实际 Figure 1 的图像与图注是否清楚呈现本方法和已有方法的区别。", details


def check(text, loc, config):
    """Return status, summary and source evidence for each presentation check."""
    start = re.search(r"\\begin\s*\{document\}", text)
    if start:
        text = " " * start.end() + text[start.end() :]
    text = text.partition(r"\end{document}")[0]
    spans = list(MATH.finditer(text))
    return {
        "equations": _equations(text, spans, loc, config.get("equations", {})),
        "symbols": _symbols(text, spans, loc, config.get("symbols", {})),
        "algorithm": _algorithm(text, loc, config.get("algorithm", {})),
        "tables": _tables(text, loc, config.get("tables", {})),
        "figure1": _figure(text, loc),
    }
