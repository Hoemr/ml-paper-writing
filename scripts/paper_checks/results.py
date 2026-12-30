"""Bind reported values and panels to registered, read-only local evidence."""

import csv
import re
from decimal import Decimal
from pathlib import Path
from statistics import mean, stdev

from .presentation import LABEL, NUMBER, _env, _value
from .project import read_json
from .source import GRAPHIC, sha


class Conflict(ValueError):
    """A definite contradiction, distinct from absent or ambiguous evidence."""


INVALID = (KeyError, TypeError, ValueError, ArithmeticError, OSError, csv.Error)


def _source(project, record):
    key = record["source"]
    path = Path(project["sources"][key])
    if not path.is_file():
        raise ValueError(f"未定位 @{key}")
    if "sha256" in record and sha(path) != record["sha256"]:
        raise Conflict(f"@{key} 的 SHA-256 与登记不一致")
    return path


def _report(fail, missing, review, subject):
    if fail:
        return "fail", f"{subject}有 {len(fail)} 处冲突。", fail + missing + review
    if missing:
        return "missing", f"{subject}有 {len(missing)} 处证据缺失或无法解析。", missing + review
    if review:
        return "review", f"{subject}需逐项核对，检查范围见明细。", review
    return "na", f"未发现需核对的{subject}。", []


def _number(raw):
    value = Decimal(str(raw))
    if not value.is_finite():
        raise ValueError(f"数值非有限 {raw}")
    return value


def _compute(record, protocol, metric, cache, project):
    """One matched observation per independent unit. Never silently drop missing values."""
    source = protocol["source"]
    if record.get("source", source) != source:
        raise Conflict(f"所用文件与协议指定的 @{source} 不同")
    column = metric["column"]
    if record.get("column", column) != column:
        raise Conflict(f"所用列与指标指定的 {column} 不同")
    if source not in cache:
        path = _source(project, protocol)
        with path.open(encoding="utf-8-sig", newline="") as f:
            reader = csv.DictReader(f, strict=True)
            fields = reader.fieldnames
            if not fields or len(set(fields)) != len(fields):
                raise ValueError("CSV 列名重复或缺失")
            cache[source] = list(reader)
    elif "sha256" in protocol:
        _source(project, protocol)
    where = record.get("where", {})
    units = record["unit"]
    if isinstance(units, str):
        units = [units]
    if not isinstance(where, dict) or not isinstance(units, list) or not units:
        raise ValueError("请登记 where 对象和 unit 列名")
    rows = [r for r in cache[source] if all(r[k] == str(v) for k, v in where.items())]
    if not rows:
        raise ValueError(f"@{source} 无匹配记录 {where}")
    if type(record["n"]) is not int or record["n"] != len(rows):
        raise Conflict(f"@{source} 有 {len(rows)} 条记录，登记 n={record['n']}")
    ids = [tuple(r[k] for k in units) for r in rows]
    if any(not v or not v.strip() for key in ids for v in key) or len(set(ids)) != len(ids):
        raise Conflict(f"@{source} 统计单位 {units} 缺失或重复")
    if "units" in protocol:
        expected = protocol["units"]
        if not isinstance(expected, list) or len(units) != 1:
            raise ValueError("units 需为单列统计单位的编号列表")
        if sorted(k[0] for k in ids) != sorted(map(str, expected)):
            raise Conflict(f"@{source} 的 {units[0]} 编号与协议不符")
    for spec in (protocol, metric):
        qualifiers = spec.get("where", {})
        if not isinstance(qualifiers, dict):
            raise ValueError("协议与指标的 where 须为对象")
        for k, expected in qualifiers.items():
            if any(r[k] != str(expected) for r in rows):
                raise Conflict(f"@{source} 存在不满足 {k}={expected} 的记录")

    values = [_number(r[column]) for r in rows]
    stat = record.get("stat", "mean")
    denom = metric.get("denominator")
    if denom:
        base = [_number(r[denom]) for r in rows]
        if stat == "wins":
            if metric["direction"] not in ("min", "max"):
                raise ValueError("胜次需 min 或 max")
            return Decimal(
                sum(a < b if metric["direction"] == "min" else a > b for a, b in zip(values, base))
            )
        if stat == "relative_drop":
            return 1 - mean(values) / mean(base)
        if metric["normalize"] == "after":
            if stat != "mean":
                raise ValueError("均值之比只支持 mean")
            return mean(values) / mean(base)
        if metric["normalize"] != "before":
            raise ValueError("归一化须指定 before 或 after")
        values = [a / b for a, b in zip(values, base)]
    elif "normalize" in metric:
        raise ValueError("归一化缺少 denominator")
    if stat == "mean":
        return mean(values)
    if stat in ("sd", "se"):
        return stdev(values) / (Decimal(len(values)).sqrt() if stat == "se" else 1)
    raise ValueError(f"不支持 {stat} 或缺少 denominator")


def _check_header(body, col, metrics, mid):
    """Only a flat header naming exactly one registered metric can refute a binding."""
    if any(tag in body for tag in (r"\multicolumn", r"\multirow", r"\cmidrule")):
        return
    head = re.split(r"\\begin\{tabular\*?\}", body)
    if len(head) != 2:
        return
    fields = re.split(r"(?<!\\)&", head[1].split(r"\\", 1)[0])
    if col <= 1 or col > len(fields):
        return
    title = re.sub(r"\\(?:textbf|mathrm|downarrow|uparrow)\b|[{}$↑↓]", "", fields[col - 1]).strip()
    matched = [k for k, m in metrics.items() if m.get("name") == title and title]
    if len(matched) == 1 and mid != matched[0]:
        raise Conflict(f"第 {col} 列表头为 {title}，与结果登记指标 {mid} 不符")


def _locate(src, tables, use, metrics, mid):
    """Only a literal unique anchor or an unambiguous primitive table cell is auditable."""
    if "anchor" in use:
        if {"label", "row", "column", "part"}.intersection(use):
            raise ValueError("一次引用请只选正文锚点或表格单元格")
        anchor = use["anchor"]
        if not isinstance(anchor, str) or not anchor.strip() or src.body.count(anchor) != 1:
            raise ValueError(f"正文锚点 {anchor!r} 必须唯一")
        pos = src.body.index(anchor) + len(anchor)
        match = re.match(
            r"\s*\$?\s*(" + NUMBER + r")(\\%)?(?![\w]|[.,]\d|\\times|\\%)", src.body[pos:]
        )
        if not match:
            raise ValueError(f"锚点 {anchor!r} 后未识别普通数字")
        return src.loc(src.begin + pos), pos + match.start(1), Decimal(match[1]), bool(match[2])

    label, row, col = use["label"], use["row"], use["column"]
    table = tables[label]
    candidates = []
    for line in re.finditer(r"(?s)(.*?)(?:\\\\|\\end\{tabular[x*]?\}|$)", table["body"]):
        cells = re.split(r"(?<!\\)&", line[1])
        if len(cells) > 1 and isinstance(row, str) and row.strip() and row in cells[0]:
            candidates.append((line, cells))
    if len(candidates) != 1:
        raise ValueError(f"{label} 首列含 {row!r} 的行数为 {len(candidates)}")
    line, cells = candidates[0]
    if type(col) is not int or not 1 <= col <= len(cells) or r"\multicolumn" in line[1]:
        raise ValueError(f"{label} 无法唯一定位第 {col} 列")
    _check_header(table["body"], col, metrics, mid)
    cell = cells[col - 1]
    part = use.get("part", "value")
    if part not in ("value", "error"):
        raise ValueError("part 只支持 value 或 error")
    values = re.split(r"\\pm(?![A-Za-z])|±", cell)
    if len(values) > 2 or (part == "error" and len(values) != 2):
        raise ValueError(f"未识别误差项 {cell}")
    value = _value(values[-1] if part == "error" else values[0])
    if not value:
        raise ValueError(f"未识别单元格数字 {cell}")
    pos = table.start("body") + line.start() + sum(len(v) + 1 for v in cells[: col - 1])
    info = f"{src.loc(src.begin + pos)} {label} 第 {col} 列 {part}"
    return info, (pos, part), value[0], value[1]


def _numeric_table(body):
    return any(
        _value(cell)
        for row in re.split(r"\\\\|\\end\{tabular", body)
        for cell in re.split(r"(?<!\\)&", row)[1:]
    )


def check(src, project):
    """Check every declared use. A partial map is never a whole-paper certification."""
    fail, missing, review = [], [], []
    tables, bindings, covered = {}, {}, set()
    displays = project.get("displays", {})
    records = project.get("results", {})
    for table in _env("table|longtable|sidewaystable|wraptable").finditer(src.body):
        labels = LABEL.findall(table["body"])
        for label in labels:
            if label in tables:
                fail.append(f"表格标签 {label} 重复")
            tables[label] = table
        if not labels and _numeric_table(table["body"]):
            review.append(f"{src.loc(src.begin + table.start())} 无标签数值表需核对来源。")

    cache = {}
    for name, item in records.items():
        try:
            pid, mid = item["protocol"], item["metric"]
            protocol, metric = project["protocols"][pid], project["metrics"][mid]
            result = _compute(item, protocol, metric, cache, project)
            digits = item["digits"]
            if type(digits) is not int or not 0 <= digits <= 15:
                raise ValueError("digits 应为 0–15 的整数")
            if not isinstance(item["uses"], list) or not item["uses"]:
                raise ValueError("uses 未登记展示位置")
        except Conflict as exc:
            fail.append(f"{name} · {exc}")
            continue
        except INVALID as exc:
            missing.append(f"{name} · 无法按登记协议重算，检查字段或文件 {exc}")
            continue

        positions = []
        for use in item["uses"]:
            try:
                if not isinstance(use, dict):
                    raise ValueError("uses 中每项须为对象")
                label = use.get("label")
                display = displays.get(label, {})
                if (
                    use.get("protocol", pid) != pid
                    or use.get("metric", mid) != mid
                    or display.get("protocol", pid) != pid
                    or ("metrics" in display and mid not in display["metrics"])
                ):
                    raise Conflict(f"{label or use} 的协议或指标与 {pid}/{mid} 不符")
                info, key, actual, percent = _locate(src, tables, use, project["metrics"], mid)
                if bindings.setdefault(key, name) != name:
                    raise Conflict(f"{info} 同一位置同时登记为 {bindings[key]} 和 {name}")
                if "anchor" not in use:
                    covered.add(label)
                expected = round(result * (100 if percent else 1), digits)
                if expected != actual:
                    raise Conflict(
                        f"{info} 稿中 {actual}，重算 {expected}，来自 @{protocol['source']}"
                    )
                positions.append(f"{info} = {actual}" + ("%" if percent else ""))
            except Conflict as exc:
                fail.append(f"{name} · {exc}")
            except INVALID as exc:
                missing.append(f"{name} · 定位或解析失败 {exc}")
        if positions:
            review.append(
                f"{name} · {pid}/{mid} @{protocol['source']} {item['unit']} n={item['n']} "
                f"{item.get('stat', 'mean')} 重算一致，{'，'.join(positions)}。"
                "请核对数据划分、训练、选点、指标定义及其余引用。"
            )
    for label, table in tables.items():
        spec = displays.get(label, {})
        if label not in covered and (spec.get("metrics") or _numeric_table(table["body"])):
            review.append(
                f"{src.loc(src.begin + table.start())} {label} 未登记结果，核对来源和全部数值。"
            )
    outside = _env("table|longtable|sidewaystable|wraptable").sub(lambda m: " " * len(m[0]), src.body)
    for table in _env("tabular|tabularx").finditer(outside):
        if _numeric_table(table["body"]):
            review.append(f"{src.loc(src.begin + table.start())} 独立数值表需核对来源。")
    if src.full and re.search(
        r"\\(?:sub)*section\*?\{[^{}]*(?:experiments?|evaluation|empirical|实验|评测|实证)"
        r"|(?:\b(?:achieves?|accuracy|outperforms?|benchmark|dataset|test set|test error)\b|实验结果|准确率)"
        r"[^。!?\n]{0,120}\d",
        src.body,
        re.I,
    ):
        review.append("核对实验节、摘要、正文、图表及附录未登记数字，确认协议一致、比较公平。")
    return _report(fail, missing, review, "实验结果")


def _panel(src, project, panel, body):
    kind = panel["kind"]
    if kind not in ("measured", "model", "truth", "illustration", "mixed"):
        raise ValueError(f"未知图源类型 {kind}")
    files = {m[1].strip() for m in GRAPHIC.finditer(body)}
    if "asset" in panel or "asset_sha256" in panel:
        asset = panel["asset"]
        if asset not in files:
            raise Conflict(f"实际插图 {sorted(files)} 与登记文件 {asset} 不符")
        if asset not in src.assets:
            raise ValueError(f"未找到插图 {asset}")
        if "asset_sha256" in panel and sha(src.assets[asset]) != panel["asset_sha256"]:
            raise Conflict(f"{asset} 图件 SHA-256 与登记不一致")
    if kind == "illustration" and not {"source", "expect", "indices", "sha256"}.intersection(panel):
        return "示意图，核对是否清楚说明示意性质。"

    path = _source(project, panel)
    verified = ""
    if "expect" in panel or "indices" in panel:
        data = read_json(path)
        expect = panel.get("expect", {})
        if not isinstance(data, dict) or not isinstance(expect, dict):
            raise ValueError("expect 及 JSON 记录均须为对象")
        for key, expected in expect.items():
            if data[key] != expected:
                raise Conflict(f"{path.name} 的 {key} 为 {data[key]!r}，登记为 {expected!r}")
        if expect:
            verified += f"已匹配 {', '.join(expect)}。"
        if "indices" in panel:
            spec = panel["indices"]
            groups, macro = data[spec["field"]], spec["macro"]
            repeat = spec.get("repeat", 1)
            if (
                not isinstance(groups, list)
                or not groups
                or not all(
                    isinstance(g, list) and g and all(type(i) is int for i in g) for g in groups
                )
                or type(repeat) is not int
                or repeat < 1
                or not re.fullmatch(r"[A-Za-z]+", macro)
            ):
                raise ValueError("indices 需整数分组、宏名及正整数重复次数")
            observed = re.findall(r"\\" + macro + r"\s*_\s*\{(\d+)\}", body)
            if not observed:
                raise ValueError(f"未在图内 TeX 找到 {macro} 的整数下标")
            expected = [i for group in groups for _ in range(repeat) for i in group]
            if list(map(int, observed)) != expected:
                raise Conflict(f"{macro} 下标 {observed} 与 {path.name} 的分组 {groups} 不一致")
            verified += f"{len(observed)} 处 {macro} 下标与 {spec['field']} 一致。"
    return (
        f"{kind} @{panel['source']} · {path.name}。{verified}核对样本与划分、坐标变换、颜色成员、"
        "图注及单例展示与学习范围。"
    )


def figure_sources(src, project):
    """Panel IDs remain separate even for a composite PDF. Never execute a renderer."""
    fail, missing, review = [], [], []
    records = project.get("figure_sources", {})
    seen, spans = set(), []
    unavailable = src.graphics()
    for fig in _env("figure|wrapfigure|teaserfigure|sidewaysfigure").finditer(src.body):
        spans.append(fig.span())
        labels = LABEL.findall(fig["body"])
        linked = [k for k in labels if k in records]
        where = src.loc(src.begin + fig.start())
        if not linked:
            review.append(
                f"{where} {', '.join(labels) or '无标签图'} 未登记来源，逐面板区分示意、"
                "真实观测、模型输出和真值。"
            )
        for label in linked:
            if label in seen:
                fail.append(f"{label} 图标签重复")
            seen.add(label)
            record = records[label]
            panels = record.get("panels", {})
            if not isinstance(panels, dict) or any(not k.strip() for k in panels):
                missing.append(f"{label} panels 须为带面板编号的对象")
                continue
            if record.get("kind") == "mixed" and len(panels) < 2:
                missing.append(f"{label} 混合图缺少逐面板登记")
            for key, panel in [("", record), *panels.items()]:
                item = f"{where} {label}" + (f"({key})" if key else "")
                try:
                    if not isinstance(panel, dict):
                        raise ValueError("面板需要独立的来源对象")
                    if key and (panel.get("kind") == "mixed" or "panels" in panel):
                        raise ValueError("请按单个面板登记来源")
                    if key and record.get("kind") != "mixed" and panel["kind"] != record["kind"]:
                        raise Conflict("面板类型与整图不符，含多种类型的图需登记为 mixed")
                    review.append(f"{item} · {_panel(src, project, panel, fig['body'])}")
                except Conflict as exc:
                    fail.append(f"{item} · {exc}")
                except INVALID as exc:
                    missing.append(f"{item} · 未定位来源或缺少字段 {exc}")
    for label in sorted(set(records) - seen):
        missing.append(f"{label} 登记图未在稿件中定位")
    for graphic in GRAPHIC.finditer(src.body):
        if not any(a <= graphic.start() < b for a, b in spans):
            review.append(
                f"{src.loc(src.begin + graphic.start())} 独立插图 {graphic[1]} 需核对来源。"
            )
    return _report(fail, missing + unavailable, review, "图件来源")
