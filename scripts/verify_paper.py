#!/usr/bin/env python3
"""Check the author's local rules against a LaTeX manuscript, without network access."""

import argparse
import datetime
import hashlib
import html
import json
import re
import sys
from pathlib import Path

from paper_checks import (
    build,
    displays,
    evidence,
    layout,
    presentation,
    project,
    results,
    structure,
    terminology,
    typesetting,
)
from paper_checks.source import Source, sha

ROOT = Path(__file__).resolve().parents[1]
LABELS = {"pass": "通过", "review": "待复核", "fail": "不符合", "missing": "未执行", "na": "不适用"}


def parser(release=False):
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("main", nargs=None if release else "?", type=Path, help="本地 LaTeX 入口文件")
    cli.add_argument(
        "--project", type=Path, help="稿件私有约定。默认查找入口旁 verification/paper.json"
    )
    default_rules = ROOT / "author-preferences.json"
    if release:
        cli.set_defaults(rules=default_rules, list=False, only=None)
    else:
        cli.add_argument("--rules", type=Path, default=default_rules)
        cli.add_argument("--list", action="store_true", help="列出适用的个人规范和参数")
        cli.add_argument("--only", help="检查范围，逗号分隔的组名或规则 ID。只报告此范围")
    cli.add_argument(
        "--kind", choices=["method", "other"], default="method", help="其他类型不套用方法论文结构"
    )
    mode = cli.add_mutually_exclusive_group()
    mode.add_argument("--baseline", type=Path, help="可读取依赖的上一版 main.tex")
    mode.add_argument("--new", action="store_true", help="没有旧稿的首次写作")
    cli.add_argument(
        "--year", type=int, default=datetime.date.today().year, help="近期文献窗口的末年"
    )
    cli.add_argument("--main-table", action="append", help="主表 label，可重复")
    cli.add_argument(
        "--directions",
        action="append",
        metavar="LABEL=min,max",
        help="主表方法列之后各列的 min/max/skip，可重复",
    )
    cli.add_argument("--ours", action="append", help="自有方法名或宏，可重复")
    cli.add_argument("--pdf", type=Path, help="成稿 PDF，默认与源文件同名")
    cli.add_argument("--log", type=Path, help="编译日志，默认与 PDF 同名")
    cli.add_argument(
        "--out",
        type=Path,
        help="交付新目录，不能覆盖已有目录"
        if release
        else "离线报告目录，写出 report.md、report.json 和待复核模板",
    )
    cli.add_argument("--review", type=Path, help="经离线审读并填写的复核记录")
    return cli


def rules(args):
    groups = project.read_json(args.rules)["groups"]
    cfg = {}
    owners = {}
    for group, block in groups.items():
        for key, row in block["rules"].items():
            if key in cfg or not row["rule"] or not row["name"]:
                raise ValueError("规则重复或不完整 " + key)
            cfg[key] = row
            owners[key] = group
    if args.ours:
        cfg["tables"]["ours"] = args.ours
    for directive in args.directions or []:
        label, _, fields = directive.partition("=")
        directions = [d.strip() for d in fields.split(",")]
        if not label or set(directions) - {"min", "max", "skip"} or set(directions) == {"skip"}:
            raise ValueError("表格方向示例 --directions tab:results=min,max,skip")
        cfg["tables"]["directions"][label] = directions
    if args.main_table:
        cfg["tables"]["main_labels"] = args.main_table
    valid_keys = set(
        "intro contributions second_section related citations literature preservation theory theorem_titles equations symbols algorithm rq tables figure1 terms terminology results figure_sources displays tails isolates spacing build".split()
    )
    valid_keys.update(typesetting.RULES)
    if set(cfg) != valid_keys:
        raise ValueError(f"个人规则缺少检查器或条目 {sorted(valid_keys ^ set(cfg))}")
    cfg["displays"]["ours"] = cfg["tables"]["ours"]
    if (
        not cfg["displays"]["display_marker"].strip()
        or not cfg["tables"]["ours"]
        or not all(w.strip() for w in cfg["tables"]["ours"])
    ):
        raise ValueError("图表归属标记及方法识别名不能为空。")
    structure.intro_counts(cfg["intro"]["paragraphs"])
    for key, field in (
        ("contributions", "count"),
        ("second_section", "number"),
        ("related", "themes"),
        ("literature", "years"),
        ("theory", "core"),
        ("tails", "max_words"),
        ("isolates", "overflow_lines"),
    ):
        val = cfg[key][field]
        if type(val) is not int or val < 1:
            raise ValueError(f"{key}.{field} 必须为正整数")
    lo, hi = cfg["tails"]["target"]
    if not 0 < cfg["tails"]["short_ratio"] <= lo <= hi <= 1 or cfg["spacing"]["gap_lines"] <= 0:
        raise ValueError("请检查版面规则的比例与行距")
    if not cfg["terms"]["avoid"] or not all(
        isinstance(k, str) and k.strip() for k in cfg["terms"]["avoid"]
    ):
        raise ValueError("avoid 需列出要检查的术语")
    scope = set(x.strip() for x in args.only.split(",")) if args.only is not None else set(groups)
    qualified = {f"{v}.{k}" for k, v in owners.items()}
    extra = scope - set(groups) - set(cfg) - qualified
    if extra:
        raise ValueError("未识别的范围 " + str(extra))
    selected = [
        k
        for k, v in cfg.items()
        if (k in scope or owners[k] in scope or f"{owners[k]}.{k}" in scope)
        and not (v.get("method_only") and args.kind != "method")
    ]
    if not selected:
        raise ValueError("没有适用的规则。检查 --kind 和 --only。")
    return groups, cfg, owners, selected


def inspect(args, cfg, selected):
    src = Source(args.main)
    if src.problems:
        raise ValueError("入口或依赖不完整，未完成检查。" + " / ".join(src.problems))
    pdf = (args.pdf or src.main.with_suffix(".pdf")).resolve()
    log = (args.log or pdf.with_suffix(".log")).resolve()
    src.styles()
    bib, issues = src.bibliography()
    files = {}
    facts = project.load(src, args.project, files)
    result = structure.check(src.text, src.loc, cfg)
    result.update(presentation.check(src.text, src.loc, cfg))
    if src.full and args.kind == "method":
        for key in ("intro", "contributions", "second_section", "related", "figure1"):
            if result[key][0] == "na":
                result[key] = ("review", "完整方法论文未识别预期内容，请核实章节或说明例外。", [])
    elif not src.full:
        for key in ("intro", "contributions", "second_section", "related", "rq", "figure1"):
            if result[key][0] == "na" and args.only and key in selected:
                result[key] = ("missing", "片段未识别该项，需完整入口或相应章节。", [])
    if src.full and args.kind == "method" and result["rq"][0] == "na":
        result["rq"] = ("review", "未识别实验章名。确认是否有实验，纯理论稿可记录不适用。", [])
    if "terms" in selected:
        result["terms"] = terminology.avoid(src, cfg["terms"])
    if "terminology" in selected:
        result["terminology"] = terminology.registry(src, facts, "terms")
    if "symbols" in selected:
        result["symbols"] = terminology.registry(src, facts, "symbols", result["symbols"])
    if "theory" in selected:
        result["theory"] = terminology.proofs(src, facts, result["theory"])
    if "displays" in selected:
        result["displays"] = displays.check(src, pdf, cfg["displays"], facts)
    if "results" in selected:
        result["results"] = results.check(src, facts)
    if "figure_sources" in selected:
        result["figure_sources"] = results.figure_sources(src, facts)
    if "citations" in selected:
        result["citations"] = evidence.citations(src, bib, issues)
    if "literature" in selected:
        result["literature"] = evidence.literature(src, bib, issues, args.year, cfg["literature"])
    if "preservation" in selected:
        old = Source(args.baseline) if args.baseline else None
        oldbib, oldissues = old.bibliography() if old else ({}, [])
        if old:
            old.styles()
            old.graphics()
            files.update({"old/" + str(k): v for k, v in old.inputs.items()})
        result["preservation"] = (
            ("na", "本次明确为首次写作，无旧稿。", [])
            if args.new
            else evidence.compare(src, old, bib, oldbib, issues + oldissues)
        )
    rendered = ("figure1", "tables", "tails", "isolates", "spacing", *typesetting.RULES)
    if set(selected).intersection(typesetting.RULES):
        result.update(typesetting.check(src))
    if set(selected).intersection((*rendered, "displays", "figure_sources", "build")):
        unavailable = src.graphics()
        if log.is_file():
            files["log"] = sha(log)
        if unavailable:
            for key in ("displays", "figure_sources", "figure_layout"):
                if key in selected and result[key][0] != "fail":
                    result[key] = (
                        "missing",
                        "缺少图件，无法完成复核。",
                        unavailable + result[key][2],
                    )
        if "build" in selected:
            result["build"] = build.check(src, pdf, log, unavailable)
        if set(selected).intersection({"tails", "isolates", "spacing"}):
            result.update(layout.check(pdf, cfg))
        for key in rendered:
            if key not in selected or result[key][0] == "na":
                continue
            state, summary, details = result[key]
            if key == "figure1":
                candidate = build.page_reference(pdf)
                if candidate:
                    details.append(candidate)
            if not pdf.is_file() or pdf.stat().st_mtime_ns < max(
                p.stat().st_mtime_ns for p in src.inputs
            ):
                if state != "fail":
                    state = "missing"
                summary = "无 PDF 或 PDF 早于输入，不能完成成品检查。" + summary
            result[key] = (state, summary, details)
    # A partial check might still cite the rendered page in a review.
    if pdf.is_file():
        files["pdf"] = sha(pdf)
    files.update({str(k): v for k, v in src.inputs.items()})
    version = {
        f.name: sha(f)
        for f in [
            Path(__file__),
            Path(__file__).with_name("audit_pseudocode.py"),
            Path(__file__).with_name("finalize_paper.py"),
            *sorted(Path(__file__).with_name("paper_checks").glob("*.py")),
        ]
    }
    stamp = {
        "files": files,
        "checker": version,
        "rules": cfg,
        "selected": selected,
        "kind": args.kind,
        "new": args.new,
        "year": args.year,
    }
    digest = hashlib.sha256(json.dumps(stamp, sort_keys=True).encode()).hexdigest()
    return result, digest, project.Locations(src, pdf, facts), files


def review_items(args, digest, rows, locations):
    """Reviewers must name evidence. Editing the report itself is never an override."""
    form = {"fingerprint": digest, "decisions": {}}
    for key, row in rows.items():
        if row["status"] == "review":
            form["decisions"][key] = {"status": "review", "evidence": ""}
            if key in (
                *typesetting.RULES,
                "citations",
                "displays",
                "tables",
                "terms",
                "terminology",
                "results",
                "figure_sources",
                "symbols",
                "theory",
                "figure1",
                "tails",
                "isolates",
                "spacing",
                "preservation",
                "equations",
                "algorithm",
                "rq",
            ):
                details = row["details"]
                if key == "citations":
                    ids = [d.split()[0] for d in details]
                else:
                    ids = [key + "-" + hashlib.sha256(d.encode()).hexdigest()[:10] for d in details]
                    seen = set()
                    for i, token in enumerate(ids):
                        if token in seen:
                            ids[i] += "-" + str(i + 1)
                        seen.add(token)
                if ids:
                    row["item_ids"] = ids
                    pending = [
                        ident
                        for ident, detail in zip(ids, details)
                        if key != "displays" or " [pass] " not in detail
                    ]
                    if pending:
                        form["decisions"][key]["coverage"] = dict.fromkeys(pending, "")
    if "intro" in form["decisions"] and any(d.startswith("A1 ") for d in rows["intro"]["details"]):
        form["decisions"]["intro"]["alignment"] = {
            k: "" for k in ("任务", "缺口", "核心洞察", "方法", "关键证据", "适用边界")
        }
    if not args.review:
        return form
    signed = project.read_json(args.review)
    if signed["fingerprint"] != digest:
        raise ValueError(
            "复核记录不属于当前成稿、规则、范围、旧稿或检查器版本。请从本轮 review-template.json 重新填写。"
        )
    for key, decision in signed["decisions"].items():
        if key not in form["decisions"]:
            raise ValueError("不得跳过未执行项或覆盖机械错误 " + key)
        state = decision["status"]
        if state == "review":
            continue
        if state not in ("pass", "fail", "na") or not decision["evidence"].strip():
            raise ValueError("复核应给出 pass/fail/na 和可核对的证据位置或不适用理由 " + key)
        if key == "intro" and state == "pass":
            expected = form["decisions"][key].get("alignment")
            if not any(d.startswith("A1 ") for d in rows[key]["details"]):
                raise ValueError("未识别摘要，无法确认对齐。请提供含摘要与引言的入口文件。")
            if expected:
                alignment = decision.get("alignment", {})
                ids = {d.split()[0] for d in rows[key]["details"]}
                if not isinstance(alignment, dict) or any(
                    not isinstance(alignment.get(k), str)
                    or not re.sub(r"[AI]\d+|[\W_]", "", alignment[k])
                    or project.EMPTY.fullmatch(re.sub(r"[AI]\d+|[\W_]|与|和", "", alignment[k]))
                    or set(re.findall(r"[AI]\d+", alignment[k])) - ids
                    or not all(
                        ids.intersection(re.findall(prefix + r"\d+", alignment[k]))
                        for prefix in ("A", "I")
                    )
                    for k in expected
                ):
                    raise ValueError(
                        "请按本轮模板补齐 decisions.intro.alignment，逐项写明有效的摘要与引言段号（如 A1、I2）及判断。"
                    )
                rows[key]["alignment"] = alignment
        expected = form["decisions"][key].get("coverage", {})
        if state == "na" and (
            expected or rows[key]["details"] or key in ("citations", "intro", "preservation")
        ):
            raise ValueError(f"{key} 有待核对象，不得整项跳过。")
        if state != "fail" and key != "intro":
            locations.validate(decision["evidence"], key)
        elif state == "pass" and project.EMPTY.fullmatch(decision["evidence"].strip()):
            raise ValueError("引言需说明对齐判断。")
        if state == "pass" and expected:
            checked = decision.get("coverage", {})
            if not isinstance(checked, dict) or checked.keys() != expected.keys():
                raise ValueError(f"{key} 需按模板覆盖全部待核编号。")
            for ident, detail in zip(rows[key]["item_ids"], rows[key]["details"]):
                if ident not in expected:
                    continue
                external = (key == "citations" and "[无引文标记]" not in detail) or key == "results"
                if key == "figure_sources" and re.search(
                    r"· (?:model|measured|truth|mixed) @", detail
                ):
                    external = True
                locations.validate(checked[ident], ident, external)
                if key in typesetting.RULES and not any(
                    m["page"] for m in project.LOCATION.finditer(checked[ident])
                ):
                    raise ValueError(f"{ident} 请标明成稿页码，如 PDF:2，并写明具体判断。")
            rows[key]["coverage"] = checked
        rows[key].update(status=state, review_evidence=decision["evidence"].strip())
    return form


def describe(groups, cfg, owners, selected):
    for key in selected:
        row = cfg[key]
        print(f"{owners[key]}/{key} · {row['name']}  {row['rule']}")
        params = {k: v for k, v in row.items() if k not in ("name", "rule", "review", "method_only")}
        if params:
            print("  参数", json.dumps(params, ensure_ascii=False))
        if row.get("review"):
            print("  核对", row["review"])


def render(report):
    lines = [
        "# 写作偏好离线核验",
        "",
        f"稿件 \x60{report['file']}\x60 · {report['kind']} · 范围 {report['scope']}",
        "",
        f"**本次结果　{report['outcome']}**",
        "",
        "只覆盖选定范围。机器筛查不能判断论文原意或替代对原文与 PDF 的审读。详见下方定位。",
        "",
        "| 分类 | 要求 | 结果 | 观察 |",
        "|---|---|---|---|",
    ]
    for key, row in report["rules"].items():
        result = LABELS[row["status"]] + ("（复核）" if row.get("review_evidence") else "")
        display = row.get("review_evidence") or row["summary"]
        display = " ".join(display.split()).replace("|", "／")
        if len(display) > 128:
            display = display[:127] + "…"
        lines.append(f"| {row['category']} | {row['name']} | {result} | {display} |")
    for key, row in report["rules"].items():
        lines += ["", f"## {key} · {row['name']}", "", row["rule"]]
        if row.get("review"):
            lines += ["", row["review"]]
        if row.get("review_evidence"):
            lines += ["", "复核依据　" + row["review_evidence"], "", "原始筛查　" + row["summary"]]
        if key == "intro" and any(d.startswith("A1 ") for d in row["details"]):

            def column(prefix):
                return "<br><br>".join(
                    html.escape(d).replace("|", "&#124;")
                    for d in row["details"]
                    if d.startswith(prefix)
                )

            lines += [
                "",
                "两栏按各自原序展示，段号无需一一对应。",
                "",
                "| 摘要 | 引言正文 |",
                "|---|---|",
                f"| {column('A')} | {column('I')} |",
            ]
            for role, finding in row.get("alignment", {}).items():
                lines.append(f"\n- **{role}**　{finding}")
        elif row["details"]:
            lines += ["", f"<details><summary>查看 {len(row['details'])} 条定位</summary>", ""]
            for i, text in enumerate(row["details"]):
                ident = row["item_ids"][i] if "item_ids" in row else ""
                detail = row.get("coverage", {}).get(ident, "")
                if ident and key != "citations":
                    text = ident + "  " + text
                lines += [
                    "    " + part
                    for part in (text + ("  |  " + detail if detail else "")).splitlines()
                ]
            lines += ["", "</details>"]
    lines += ["", f"输入指纹　\x60{report['fingerprint']}\x60"]
    return "\n".join(lines) + "\n"


def run(args):
    groups, cfg, owners, selected = rules(args)
    if args.list:
        describe(groups, cfg, owners, selected)
        return 0
    if not args.main:
        raise ValueError("需要稿件路径。查看规则请用 --list。")
    raw, digest, locations, files = inspect(args, cfg, selected)
    rows = {}
    for key in selected:
        state, summary, detail = raw[key]
        rule = cfg[key]
        status = "review" if state == "pass" and rule.get("review") else state
        rows[key] = dict(
            category=groups[owners[key]]["name"],
            name=rule["name"],
            rule=rule["rule"],
            status=status,
            observed=state,
            summary=summary,
            details=detail,
            review=rule.get("review"),
        )
    form = review_items(args, digest, rows, locations)
    states = {r["status"] for r in rows.values()}
    code = (
        2
        if "missing" in states or states == {"na"}
        else 1
        if "fail" in states
        else 3
        if "review" in states
        else 0
    )
    outcome = ["所选适用项已通过", "存在不符合项", "未完成或无适用项", "需离线复核"][code]
    report = dict(
        file=str(args.main.resolve()),
        fingerprint=digest,
        inputs=files,
        kind=args.kind,
        scope=args.only or "全部默认项",
        outcome=outcome,
        code=code,
        rules=rows,
    )
    for row in rows.values():
        print(
            f"{LABELS[row['status']]:4}  {row['name']} · {row.get('review_evidence', row['summary'])}"
        )
    print(outcome)
    if args.out:
        args.out.mkdir(parents=True, exist_ok=True)
        output = {
            "report.md": render(report),
            "report.json": json.dumps(report, ensure_ascii=False, indent=2) + "\n",
            "review-template.json": json.dumps(form, ensure_ascii=False, indent=2) + "\n",
        }
        if any(
            (args.out / name).is_symlink() or (args.out / name).resolve() == args.rules.resolve()
            for name in output
        ):
            raise ValueError("报告文件与配置路径或符号链接冲突。请使用独立输出目录。")
        if args.review and any(
            (args.out / name).resolve() == args.review.resolve() for name in output
        ):
            raise ValueError("请将填写后的模板另存为 review.json。")
        protected = {Path(p).resolve() for p in files if Path(p).is_absolute()}
        protected.update(Path(p[4:]).resolve() for p in files if p.startswith("old/"))
        if any((args.out / name).resolve() in protected for name in output):
            raise ValueError("报告不能覆盖稿件或证据。请选择独立输出目录。")
        for name, content in output.items():
            (args.out / name).write_text(content, encoding="utf-8")
        print(args.out / "report.md")
    return code


if __name__ == "__main__":
    try:
        sys.exit(run(parser().parse_args()))
    except (OSError, ValueError, KeyError, TypeError, AttributeError) as err:
        print(f"检查未完成 · {err}", file=sys.stderr)
        sys.exit(2)
