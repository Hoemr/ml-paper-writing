"""Inspect each float in isolation. A caption or page-wide match cannot label a plot."""

import re
from decimal import Decimal

from .artifacts import graphics_text
from .presentation import LABEL, _env, _excerpt
from .source import GRAPHIC

FLOATS = _env("figure|wrapfigure|teaserfigure|sidewaysfigure|table|sidewaystable|longtable|wraptable")
OTHER = re.compile(
    GRAPHIC.pattern + r"|\\begin\s*\{(?:tabular[x*]?|tikzpicture|picture)\}|\\captionof\b"
)
CAPTION = re.compile(r"\\(?:sub)?caption(?:box)?\*?\s*(?:\[[^]]*\]\s*)?\{")
ABLATION = re.compile(r"\b(?:ablat\w*|w/o|without|remove[ds]?)\b|消融|去掉|移除", re.I)
DIRECTIONS = {
    "min": r"↓|(?:lower|smaller)(?: is)? better|越[小低]越好",
    "max": r"↑|(?:higher|larger|greater)(?: is)? better|越[大高]越好",
    "target": r"clos(?:er|est)\b|越接近|最接近",
}
ARROWS = {"min": "↓", "max": "↑", "target": "越接近目标越好", "descriptive": "描述量"}
# Only simple formatting commands are safe to ignore. A custom macro may draw labels.
STYLE = re.compile(
    r"\\(?:text(?:bf|it|normal|sf|rm|tt)?|mathrm|mathbf|mathit|mathsf|mbox|underline|uline|"
    r"emph|bfseries|itshape|centering|small|footnotesize|scriptsize|tiny|toprule|bottomrule|"
    r"midrule|hline|pm|num|quad|qquad)\b|\\[!,;:() ]"
)


def _without_captions(body):
    # Remove every balanced caption, including nested font commands and short titles.
    while m := CAPTION.search(body):
        depth = 1
        for token in re.finditer(r"(?<!\\)[{}]", body[m.end() :]):
            depth += 1 if token[0] == "{" else -1
            if depth == 0:
                body = body[: m.start()] + " " + body[m.end() + token.end() :]
                break
        else:
            return body[: m.start()] + r"\unparsed"
    return body


def _visible(body):
    body = body.replace("\n", " ")
    body = re.sub(r"\\(?:begin|end)\{tabular\}(?:\{[lrc| ]+\})?", "", body)
    body = re.sub(r"\\multicolumn\s*\{\d+\}\s*\{[lrc| ]+\}\s*", " ", body)
    body = re.sub(r"\\(?:rowcolor|cellcolor|color|textcolor)(?:\[[^]]*\])?\s*\{[^{}]*\}", "", body)
    body = re.sub(r"\\(?:text)?downarrow\b", "↓", body)
    body = re.sub(r"\\(?:text)?uparrow\b", "↑", body)
    body = STYLE.sub("", body.replace(r"\\", "\n").replace(r"\%", "%"))
    return re.sub(r"[{}$]", "", body).replace("~", " ")


def _term(name):
    return re.compile(r"(?<![\w\\])" + re.escape(name).replace(r"\ ", r"\s+") + r"(?!\w)", re.I)


def _target_matches(target, text):
    if target is None:
        return bool(re.search(r"\d|truth|true|reference|target|真值|目标", text, re.I))

    def number(token):
        return Decimal(token.rstrip("%")) / (100 if token.endswith("%") else 1)

    pattern = r"[+-]?(?:\d+(?:\.\d*)?|\.\d+)%?"
    if not re.fullmatch(pattern, str(target)):
        return str(target).casefold() in text.casefold()
    return any(number(v) == number(str(target)) for v in re.findall(pattern, text))


def _metric(metric, fields, uncertain):
    name, direction = metric["name"], metric["direction"]
    expected = ARROWS[direction]
    if direction == "target":
        expected += f"（{metric.get('target', '真值或指定目标')}）"
    hits = []
    for field in fields:
        for found in _term(name).finditer(field):
            tail = field[found.end() :].lstrip(" \n\t,:：()（）[%]−-")
            # PDF math fonts may encode an intervening symbol as a private-use glyph.
            tail = re.sub(r"^[\ue000-\uf8ff]\s*[A-Za-z]?\s*(?=[↑↓])", "", tail)
            # A named metric followed by a math symbol and an explicit arrow.
            tail = re.sub(r"^\\[A-Za-z]+(?:_[A-Za-z0-9])?\s*(?=[↑↓])", "", tail)
            actual = next((d for d, pat in DIRECTIONS.items() if re.match(pat, tail, re.I)), None)
            if actual == "target" and not _target_matches(metric.get("target"), tail[:60]):
                return "review", f"{name} 应标明{expected}，请核对目标和单位。{_excerpt(field)}"
            hits.append(actual)
    if not hits:
        return "review", f"未定位指标名 {name}，核对缩写、文字层和{expected}。"
    evidence = "、".join(ARROWS[d] if d else "未见方向" for d in hits)
    msg = f"{name} 期望{expected}，检查结果为{evidence}。"
    if direction == "descriptive":
        return ("review" if any(hits) else "pass"), msg
    if any(d and d != direction for d in hits):
        return "fail", msg
    if not all(hits):
        if direction == "target" and any(
            re.search(r"\btruth\s*\(closer (?:is )?better\)", f, re.I) for f in fields
        ):
            return "review", f"{name} 发现共享真值图例，请核对对应的面板和轴。"
        return ("review" if uncertain else "fail"), msg
    return "pass", msg


def check(src, pdf, cfg, project):
    """Use only this float's visible table fields and included artwork, never a whole PDF page."""
    records = project.get("displays", {})
    metrics = project.get("metrics", {})
    marker = cfg.get("display_marker", "(ours)")
    owners = cfg.get("ours", [])
    artwork = graphics_text(src)
    statuses, details, seen = set(), [], set()

    def note(status, message):
        statuses.add(status)
        details.append(f"{where} [{status}] {message}")

    for obj in FLOATS.finditer(src.body):
        body = obj["body"]
        labels = LABEL.findall(body)
        registered = set(labels).intersection(records)
        where = f"{src.loc(src.begin + obj.start())} {obj['env']} {', '.join(labels) or '无标签'}"
        if seen.intersection(registered):
            note("fail", "同一标签用于多个图表，不能确定对应关系。")
        seen.update(registered)
        if len(registered) > 1:
            note("review", "一个环境有多项登记，请逐面板检查各自的图例和方向。")
            continue
        record = records[next(iter(registered))] if registered else {}
        role = record.get("role")
        owned = record.get("ours")
        keys = record.get("metrics", [])
        if not registered:
            note("review", "未登记图表，核对角色、自有方法和每个指标的方向。")
        elif (
            role not in ("method", "comparison", "data", "illustration")
            or type(owned) is not bool
            or not isinstance(keys, list)
            or not all(isinstance(k, str) for k in keys)
        ):
            note("missing", "图表需有角色、是否含自有方法及指标编号列表。")
            continue

        content = LABEL.sub("", _without_captions(body))
        files = [m[1].strip() for m in GRAPHIC.finditer(content)]
        raw = GRAPHIC.sub("", content)
        visible = _visible(raw)
        fields = re.split(r"[&\n]", visible)
        unknown = bool(re.search(r"\\[A-Za-z]+", visible) or r"\multicolumn" in raw)
        is_plot = "figure" in obj["env"] or bool(files)
        for filename in files:
            text = artwork.get(filename, "")
            if text:
                fields.append(text)
            elif role == "data" and owned is False and not keys:
                note("pass", f"{filename} 已登记为纯输入，免方法和方向标记。")
            else:
                note("review", f"{filename} 无可提取文字，请打开对应面板核对图例和各轴。")
        uncertain = unknown or is_plot or not any(x.strip() for x in fields)
        if unknown or is_plot:
            if not (role == "data" and owned is False and not keys):
                note("review", "在成稿核对图例对应、各轴和宏的实际显示。" + " ".join(files))
        elif not any(x.strip() for x in fields):
            note("review", "未解析到图表内容。")

        marker_re = re.compile(re.escape(marker), re.I)
        marked = [f for f in fields if marker_re.search(" ".join(f.split()))]
        named = [f for f in fields if any(_term(n).search(marker_re.sub("", f)) for n in owners)]
        if owned or named:
            if owned is False and named:
                note("review", "登记为无自有方法，但内容命中识别名，请核对角色。")
            if not marked:
                note("review" if uncertain else "fail", f"未在方法行、配置列或图例中见到 {marker}。")
            elif named and not any(f in marked for f in named):
                note("review" if uncertain else "fail", f"{marker} 与自有方法不在同一单元格。")
            else:
                note("pass", f"见 {marker}。{_excerpt(marked[0])}")
        elif marked:
            note("review", f"发现 {marker}，请核对图表的作者归属登记。")
        elif role == "data":
            note("pass", "纯数据图表，无自有方法标记要求。")

        if (
            record.get("ablation")
            or ABLATION.search(raw)
            or re.search(r"\bablation\w*\b|消融", body, re.I)
        ):
            note("review", "消融需能辨认完整方法、去掉和保留的组件以及同时改变的其他条件。")
        if role == "comparison" and not keys:
            note("review", "比较图表未登记指标，请核对各轴与各列。")
        for key in keys:
            metric = metrics.get(key)
            if (
                not metric
                or not isinstance(metric.get("name"), str)
                or not metric["name"].strip()
                or not isinstance(metric.get("direction"), str)
                or metric["direction"] not in ARROWS
            ):
                note("missing", f"未找到指标 {key} 的名称或方向。")
                continue
            status, message = _metric(metric, fields, uncertain)
            note(status, f"{key} {message}")
        if registered and not keys and owned is False and role in {"method", "illustration"}:
            note("pass", "登记为无本文方法和指标的说明对象。")

    # Do not silently lose non-floating graphics or tables in a source fragment.
    outside = FLOATS.sub(lambda m: " " * len(m[0]), src.body)
    for m in OTHER.finditer(outside):
        where = src.loc(src.begin + m.start())
        note("review", f"浮动环境外的图表需定位后单独核对。{_excerpt(m[0])}")
    for label in sorted(set(records) - seen):
        where = src.loc(src.begin)
        note("missing", f"未定位已登记图表 {label}。")
    if not statuses:
        return "na", "未发现图表或已登记对象。", []
    status = next(s for s in ("fail", "missing", "review", "pass") if s in statuses)
    return status, f"已定位 {len(seen)} 个登记标签。逐图表核对归属、方向与消融。", details
