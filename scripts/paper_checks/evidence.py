"""Offline source evidence. No title lookup or external fact checking is implied."""

import collections
import difflib
import re

from .source import CITE

IGNORE = re.compile(
    r"\\(?:label|(?:c|C|eq|auto|page)?ref|url|path|includegraphics|bibliography|bibliographystyle|begin|end|index)\*?"
    r"(?:\[[^\]]*\])?\{[^{}]*\}|\\href\{[^{}]*\}"
)
LABEL = re.compile(r"\\label\s*\{([^}]+)\}")
TITLE = re.compile(r"\\(?:sub)*section\*?\s*(?:\[[^]]+\])?\{([^{}]+)\}")
NUMBER = re.compile(r"(?<![\w.])[-+]?\d+(?:\.\d+)?(?:\\%|%|[eE][+-]?\d+)?(?!\w)")
DISPLAY = re.compile(
    r"\\(?:\[.*?\\\]|begin\{(equation|align|gather|multline|displaymath)\*?\}.*?\\end\{\1\*?\})", re.S
)


def flat(text):
    return " ".join(text.split())


def removable(m):
    return " " * len(m[0])


def claim_rows(src):
    """All prose candidates, including uncited clauses. Never infer support from a key."""
    text = DISPLAY.sub(removable, src.body)
    text = IGNORE.sub(removable, text)
    text = re.sub(r"\\(?:sub)*section\*?\s*\{[^{}]*\}", removable, text)
    text = re.sub(
        r"(?m)^[ \t]*\\(?:icml(?:title|author|affiliation|correspondingauthor|keywords)|title|author|email|affiliation|maketitle|printAffiliationsAndNotice|twocolumn)\b[^\n]*",
        removable,
        text,
    )
    breaks = re.compile(
        r"(?:\n\s*\n|(?<=[。！？；;])|(?<=[.!?])\s+(?=[A-Z\\])|(?<=,)\s+(?=(?:while|but|whereas)\b)|(?<=\})\s+(?=(?:and|but|or|while)\b))"
    )
    last = 0
    for end in [m.start() for m in breaks.finditer(text)] + [len(text)]:
        snippet = text[last:end]
        offset = last + len(snippet) - len(snippet.lstrip())
        last = end
        excerpt = flat(snippet)
        if not excerpt:
            continue
        keys = [k.strip() for m in CITE.finditer(excerpt) for k in m[1].split(",")]
        chars = re.sub(r"\$[^$]*\$|\\\w+\*?", "", excerpt)
        if not keys and len(re.findall(r"[a-zA-Z\u4e00-\u9fff]", chars)) < 6:
            continue
        yield (src.loc(src.begin + offset), keys, excerpt)


def citations(src, bib, issues):
    missing = sorted(src.cites - bib.keys())
    notes = list(issues)
    for m in CITE.finditer(src.body):
        absent = sorted(set(x.strip() for x in m[1].split(",")) & set(missing))
        if absent:
            notes.append(f"{src.loc(src.begin + m.start())} 未解析 {', '.join(absent)}")
    rows = list(claim_rows(src))
    for i, (loc, keys, snippet) in enumerate(rows, 1):
        tag = "、".join(keys) or "无引文标记"
        notes.append(f"C{i} {loc} [{tag}] {snippet}")
    state = "missing" if issues or not rows else "fail" if missing else "review"
    return (
        state,
        f"{len(rows)} 个文本片段，{sum(not keys for _, keys, _ in rows)} 个未见引文标记，"
        f"{len(missing)} 个引用键未解析。逐句区分本文证据与外部主张。",
        notes,
    )


def literature(src, bib, issues, year, cfg):
    first = year - cfg["years"] + 1
    found = 0
    detail = list(issues)
    for key in sorted(src.cites):
        entry = bib.get(key, "")
        m = re.search(r'(?i)\b(?:date|year)\s*=\s*["{]?\s*(\d{4})', entry)
        names = re.search(
            r'(?i)\bauthor\s*=\s*["{](.*?)(?:["}]\s*,\s*[a-z]+\s*=|[\n}]\s*\Z)', entry, re.S
        )
        names = flat(names[1]) if names else "作者待核"
        names = re.split(r"\s+and\s+", names, flags=re.I)[0]
        age = int(m[1]) if m else 0
        found += int(first <= age <= year)
        detail.append(f"{key} · {age or '年份待核'} · {names[:90]}")
    state = "missing" if issues or src.cites - bib.keys() else "review"
    return (
        state,
        f"被引用的 {len(src.cites)} 项中 {found} 项发表于 {first}–{year}。需核对同行与主题覆盖。",
        detail,
    )


def compare(src, old, bib, oldbib, issues):
    if not old or old.problems or issues:
        return (
            "missing",
            "缺少完整旧稿或书目，无法验证删减。",
            ([] if not old else old.problems + issues),
        )
    if src.full != old.full:
        return "missing", "新旧稿检查范围不同，请提供同级入口。", []
    if src.main == old.main:
        return "missing", "旧稿和当前稿指向同一文件，请提供修改前的独立副本。", []
    notes = []
    shared = [p.name for p in set(src.inputs) & set(old.inputs) if p.suffix == ".tex"]
    if shared:
        notes.append("旧稿与现稿共用源码依赖，无法还原这些文件的旧内容：" + "、".join(sorted(shared)))
    for what, before, after in (
        ("引文键", old.cites, src.cites),
        ("书目", oldbib, bib),
        ("标签", LABEL.findall(old.body), LABEL.findall(src.body)),
        ("章节", TITLE.findall(old.body), TITLE.findall(src.body)),
    ):
        removed = sorted(set(before) - set(after))
        if removed:
            notes.append(f"旧稿独有的{what} · {', '.join(removed)}")
    for k in sorted(bib.keys() & oldbib.keys()):
        if flat(bib[k]) != flat(oldbib[k]):
            notes.append(f"书目内容变化，核对身份 {k}")
    before, after = old.body, src.body

    # Whole-line replacements are leads for comparison, not proof of data loss.
    def values(body):
        return collections.Counter(NUMBER.findall(CITE.sub("", IGNORE.sub("", body))))

    delta = values(before) - values(after)
    if delta:
        notes.append(
            "数值出现次数减少（含公式与编号） · " + "，".join(f"{n} ×{c}" for n, c in delta.items())
        )
    a, b = before.splitlines(), after.splitlines()
    where = [old.begin]
    for line in before.splitlines(keepends=True):
        where.append(where[-1] + len(line))
    for tag, i, j, u, v in difflib.SequenceMatcher(None, a, b, autojunk=False).get_opcodes():
        if tag in ("delete", "replace") and flat(" ".join(a[i:j])):
            notes.append(
                f"旧稿 {old.loc(where[i])} "
                + ("已删或移动" if tag == "delete" else "改写")
                + " · "
                + flat(" ".join(a[i:j]))[:175]
            )
    return (
        "missing" if shared else "review" if notes else "pass",
        f"旧稿与现稿正文长度 {len(flat(before))} → {len(flat(after))} 字符，"
        f"共 {len(notes)} 项变化线索。改名、移动及缩写需与内容损失区分。",
        notes,
    )
