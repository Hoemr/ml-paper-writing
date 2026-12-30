"""Check declared names and links, leaving inferred equivalences for review."""

import re

from .artifacts import graphics_text
from .evidence import IGNORE, LABEL, flat, removable
from .source import CITE

ALIAS = re.compile(
    r"\b(?:also (?:known as|called)|call(?:s|ed)? this|refer(?:s|red)? to this as)\b|又称|亦称|也称为",
    re.I,
)


def literal(name, *, exact=False):
    if not isinstance(name, str) or not name.strip():
        raise ValueError("名称、符号与排除词必须是非空字符串。")
    left = r"(?<![a-zA-Z0-9_])" if re.match("[a-zA-Z0-9_]", name[0]) else ""
    right = r"(?![a-zA-Z0-9_])" if re.match("[a-zA-Z0-9_]", name[-1]) else ""
    expr = r"[\s~]+".join(map(re.escape, name.split())) if not exact else re.escape(name)
    return re.compile(left + expr + right, 0 if exact else re.I)


def passages(src):
    yield None, CITE.sub(removable, IGNORE.sub(removable, src.body))
    yield from graphics_text(src).items()


def hits(src, pattern):
    for file, text in passages(src):
        for m in pattern.finditer(text):
            position = file or src.loc(src.begin + m.start())
            yield f"{position} · {flat(text[max(0, m.start() - 34) : m.end() + 42])}"


def avoid(src, cfg):
    findings = list(hits(src, ALIAS))
    for word in cfg["avoid"]:
        findings.extend(hits(src, literal(word)))
    for name, text in graphics_text(src).items():
        if not text:
            findings.append(f"{name} 无可用文字层，逐面板审读。")
    missing = src.graphics()
    if missing:
        return "missing", "缺少图件，未查完图内文字。", missing + findings
    return (
        "review" if findings else "pass",
        f"避用词、别称或图层需复核 {len(findings)} 处。",
        findings,
    )


def registry(src, project, key, previous=None):
    symbols = key == "symbols"
    records = project.get(key, {})
    errors, details = [], []
    names = {}
    labels = set(LABEL.findall(src.body))
    metadata = []
    for ident, item in records.items():
        field = "tex" if symbols else "name"
        allowed = {field, "defined_at", "role", "scope", "aliases", "forbidden"}
        if symbols:
            allowed.add("type")
        if set(item) - allowed:
            raise ValueError(f"{key}.{ident} 未识别字段 {sorted(set(item) - allowed)}")
        canonical, site = item[field], item["defined_at"]
        role = item.get("role", "")
        if not isinstance(role, str) or not role.strip() or not isinstance(site, str):
            raise ValueError(f"{key}.{ident} 缺角色或定位。")
        if site not in labels and not any(site == f"{path}:{n}" for path, n in src.lines):
            errors.append(f"{ident} 未找到定义位置 {site}")
        if symbols:
            if not isinstance(item.get("type"), str) or not item["type"].strip():
                raise ValueError(f"symbols.{ident} 缺 type。")
            role = f"{role} / {item['type']}"
        aliases, forbidden = item.get("aliases", []), item.get("forbidden", [])
        if not isinstance(aliases, list) or not isinstance(forbidden, list):
            raise ValueError(f"{ident} 的 aliases 和 forbidden 应为列表。")
        for name in [canonical, *aliases]:
            literal(name, exact=symbols)
            identity = (item.get("scope", "global"), name if symbols else flat(name).casefold())
            if identity in names and names[identity] != ident:
                errors.append(f"{names[identity]} 与 {ident} 在同一作用域共用 {name}。")
            names[identity] = ident
        for old in forbidden:
            errors.extend(
                f"{ident} 禁用 {old}，规范写法 {canonical} · {h}"
                for h in hits(src, literal(old, exact=symbols))
            )
        uses = list(hits(src, literal(canonical, exact=symbols)))
        observation = uses[0] if uses else "未检出原名，请查宏、定义和图层。"
        metadata.append(f"{ident} · {site} · {canonical} · {role} · {observation}")
    if not symbols:
        for old in project.get("exclude", []):
            errors.extend(f"排除项 {old} · {h}" for h in hits(src, literal(old)))
        for name, text in graphics_text(src).items():
            details.append(
                f"{name} · 核对面板中的方法、消融与指标名 · {flat(text)[:150] or '无可用文字层'}"
            )
        details.extend(hits(src, ALIAS))
        if src.graphics():
            return "missing", "缺少待检查的图件。", src.graphics() + errors + details
        if not records:
            details.append("逐项核对核心名称、简称、定义位置和用途，未登记时不能自动判断是否同义。")
    if errors:
        return "fail", f"发现 {len(errors)} 处明确冲突。", errors + metadata + details
    if previous:
        if not records or previous[0] in ("missing", "fail"):
            return previous
        details.extend(previous[2])
    return "review", "对照定义逐项检查角色和作用域，确认图文一致。", metadata + details


REF = re.compile(
    r"\\(?:[cC]?ref|autoref|eqref|[cC]refrange)\*?\s*\{([^{}]+)\}|\\hyperref\[([^\]]+)\]"
)


def refs(text):
    return {name.strip() for m in REF.finditer(text) for name in (m[1] or m[2]).split(",")}


def proofs(src, project, previous):
    pairs = project.get("proofs", {})
    if previous[0] in ("missing", "fail"):
        return previous
    parts = re.split(r"\\(?:appendix\b|begin\{appendices\})", src.body, maxsplit=1)
    main, appendix = parts[0], parts[-1]
    issues, notes = [], []
    starts = {m[1]: m.end() for m in LABEL.finditer(appendix)}
    if len(parts) == 2:
        for stmt in re.finditer(
            r"\\begin\{(theorem|thm|lemma|proposition|prop|corollary)\*?\}(.*?)\\end\{\1\*?\}",
            main,
            re.S,
        ):
            labels = LABEL.findall(stmt[2])
            if labels and labels[0] not in pairs and labels[0] in refs(appendix):
                notes.append(f"{labels[0]} · 附录引用了该结论，核对正文是否指向相应证明。")
    for result, target in pairs.items():
        if not isinstance(target, str) or not target:
            raise ValueError("proofs 应为结论标签到附录标签的映射。")
        pair = f"{result} → {target}"
        if result not in LABEL.findall(main) or target not in starts:
            issues.append(f"{pair} 未找到结论或证明位置。")
            continue
        # Common numbered cross-references are checkable. Custom macros need a reader.
        linked = any({target, result} <= refs(par) for par in re.split(r"\n\s*\n", main))
        section = re.split(r"\\(?:sub)*section\*?\s*[\[{]", appendix[starts[target] :], 1)[0]
        proof_envs = re.findall(r"\\begin\{proof\}(.*?)\\end\{proof\}", section, re.S)
        if target not in refs(main) and target not in main:
            issues.append(f"{pair} 正文未回指证明。")
        elif (
            proof_envs
            and not any(result in refs(body) for body in proof_envs)
            and any(re.match(r"\s*\[", body) and refs(body.split("]", 1)[0]) for body in proof_envs)
        ):
            issues.append(f"{pair} 证明标题回指了其他结论。")
        else:
            confirmed = linked and any(result in refs(body) for body in proof_envs)
            notes.append(
                f"{pair} · "
                + ("检出双向引用，复核推导。" if confirmed else "手工核对指向、证明和回链。")
            )
    if issues:
        return "fail", "声明的证明映射不一致。", issues + notes
    if not notes:
        return previous
    return "review", "检查主文结论与附录证明。", notes + previous[2]
