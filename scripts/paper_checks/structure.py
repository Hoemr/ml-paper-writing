"""Structural signals in expanded TeX. All offsets refer to the caller's text."""

import re

# Keep indices stable when ignoring non-prose. Preserve paragraph breaks outside floats.
IGNORE = re.compile(
    r"\\begin\s*\{((?:figure|table|algorithm|wrapfigure|wraptable|verbatim|lstlisting)\*?)\}"
    r".*?\\end\s*\{\1\}|\\(?:label|index)\s*\{[^{}]*\}|\\(?:noindent|centering|smallskip|medskip|bigskip)\b",
    re.S,
)
HEAD = re.compile(
    r"\\(section|subsection|subsubsection|paragraph|subparagraph)(\*?)"
    r"\s*(?:\[[^\]]*\]\s*)?\{((?:[^{}]|\{(?:[^{}]|\{[^{}]*\})*\})*)\}"
)
INTRO = r"\bintroduction\b|引言|绪论"
ABSTRACT = re.compile(r"\\begin\s*\{abstract\}(.*?)\\end\s*\{abstract\}", re.S)
SETUP = (
    r"problem\s+(?:setup|setting|formulation|definition|statement)|问题(?:设置|设定|定义|描述|形式化)"
)
RELATED = (
    r"related\s+(?:work|research|literature)|prior work|literature review|相关(?:工作|研究)|文献综述"
)
EXPERIMENT = r"\b(?:experiments?|experimental (?:results|evaluation|study|setup)|evaluations?|empirical (?:study|evaluation)|results)\b|实验|评估"
CONTRIB = re.compile(
    r"(?:^|(?<=[.!?。？！])\s*)([^.!?。？！]*?(?:\bcontributions?\b|\bwe contribute\b|贡献|创新点)"
    r"[^.!?。？！]*[.!?。？！]?)$",
    re.I,
)
LEAD = re.compile(
    r"(?:^|(?<=[.!?。！？\n]))\s*(?:\\(?:textbf|emph|paragraph)\{)?"
    r"(?:(?:our|we|this (?:paper|work))\b[^.?!\n]{0,70}\bcontributions?\b|"
    r"contributions?\b|(?:本文|我们的?)?[^。\n]{0,10}贡献)[^.!?。！？:\n]*[.。:：}]",
    re.M | re.I,
)
ORDER = re.compile(
    r"(?:^|(?<=[.!?。;；]))\s*(?:\\(?:textbf|emph)\{)?(?:"
    r"(?:first|second|third|fourth|fifth|lastly|finally|首先|其次|最后|第[一二三四五])[,，、：.}]|"
    r"\((?:i{1,3}|iv|v|\d+)\)|（[一二三四五\d]+）|\d+[.)、])\s*",
    re.I | re.M,
)
LIST = re.compile(
    r"\\begin\s*\{(itemize|enumerate|description|compactitem|compactenum)\}"
    r"(.*?)\\end\s*\{\1\}",
    re.S,
)
ITEM = re.compile(r"\\item\b\s*(?:\[[^\]]*\])?")
THEOREM = re.compile(r"\\begin\s*\{(theorem|thm|proposition|prop|定理|命题)\*?\}\s*(\[)?", re.I)
RQ = r"(?:RQ|research\s+question|研究问题|问题)\s*[-~#]?\s*([0-9]+|[一二三四五六七八九十]+)(?![a-zA-Z0-9])"
QUESTION = re.compile(r"^[（(\[]?\s*" + RQ, re.I)
ANSWER = re.compile(
    r"(?:answer(?:s)?\s*(?:to|for)?|回答|答案|结论)\s*[:：]?\s*"
    + RQ
    + r"|"
    + RQ
    + r"\s*(?:的)?\s*(?:answer|答案|回答|结论)",
    re.I,
)


def clean(s):
    s = re.sub(
        r"\\(?:textbf|textit|emph|textsc|underline|paragraph|subsection)\*?\{([^{}]*)\}", r"\1", s
    )
    return re.sub(r"\s+", " ", s).strip()


def paragraphs(text, start, end):
    body = re.sub(r"\\par\b", "\n\n  ", text[start:end])
    for m in re.finditer(r"\S.*?(?=\n[ \t]*\n|\Z)", body, re.S):
        value = clean(m.group())
        if value:
            yield start + m.start(), value


def intro_counts(value):
    """Support the original single number and a list of permitted counts."""
    counts = value if isinstance(value, list) else [value]
    if not counts or any(type(n) is not int or n < 1 for n in counts):
        raise ValueError("intro.paragraphs 必须是正整数或非空的正整数列表")
    return sorted(set(counts))


def check(text, loc, config):
    result = {
        k: ("na", "未检测到适用的章节或环境。", [])
        for k in (
            "intro",
            "contributions",
            "second_section",
            "related",
            "theory",
            "theorem_titles",
            "rq",
        )
    }

    def note(at, excerpt):
        return f"{loc(at)} {clean(excerpt)[:95]}"

    def count(key, option, default):
        return config.get(key, {}).get(option, default)

    def matches(pattern, title):
        return re.search(pattern, title, re.I)

    text = IGNORE.sub(lambda m: " " * len(m.group()), text)
    start = text.find(r"\begin{document}")
    start = max(start, 0)
    end = text.find(r"\end{document}", start)
    end = end if end >= 0 else len(text)
    appendix = re.search(
        r"\\(?:appendix\b|begin\s*\{appendices\}|section\*?\{(?:appendix|appendices|附录))",
        text[start:end],
        re.I,
    )
    stop = start + appendix.start() if appendix else end
    heads = list(HEAD.finditer(text, start, stop))
    sections = [h for h in heads if h[1] == "section"]
    numbered = [h for h in sections if not h[2]]

    def boundary(h):
        return next((s.start() for s in sections if s.start() > h.start()), stop)

    intro = next((h for h in sections if matches(INTRO, h[3])), None)
    if intro:
        a, b = intro.end(), boundary(intro)
        lists = list(LIST.finditer(text, a, b))
        target = lists[-1] if lists else None
        cue = list(LEAD.finditer(text, a, b))
        inline = list(ORDER.finditer(text, cue[-1].end(), b)) if not target and cue else []
        cutoff = target.start() if target else cue[-1].start() if inline else b
        prose = list(paragraphs(text, a, cutoff))
        lead = None
        if target and prose:
            at, last = prose[-1]
            # The transition may immediately follow the last body sentence.
            marker = CONTRIB.search(last)
            if marker:
                lead = marker[1]
                prose.pop()
                if last[: marker.start()].strip():
                    prose.append((at, last[: marker.start()].strip()))
        allowed = intro_counts(count("intro", "paragraphs", [4, 5]))
        abstract = ABSTRACT.search(text, start, intro.start())
        abstract_head = next(
            (h for h in sections if h.start() < intro.start() and re.fullmatch(r"abstract|摘要", h[3].strip(), re.I)),
            None,
        )
        if abstract:
            summary = list(paragraphs(text, *abstract.span(1)))
        elif abstract_head:
            summary = list(paragraphs(text, abstract_head.end(), boundary(abstract_head)))
        else:
            summary = []
        ambiguous = len(lists) > 1 or (target and not lead)
        status = "review" if ambiguous or len(prose) in allowed else "fail"
        message = f"引言正文识别到 {len(prose)} 段，允许 {' 或 '.join(map(str, allowed))} 段。"
        if ambiguous:
            message += "请核实贡献与正文分界。"
        message += "须逐段复核与摘要的对应。" if summary else "未识别摘要，缺少内容对齐依据。"
        result["intro"] = (
            status,
            message,
            [f"A{i} {loc(pos)} {p}" for i, (pos, p) in enumerate(summary, 1)]
            + [f"I{i} {loc(pos)} {p}" for i, (pos, p) in enumerate(prose, 1)]
            or [note(intro.start(), intro[3])],
        )
        if inline:
            n = count("contributions", "count", 3)
            values = [
                (m.start(), clean(text[m.end() : endpos]))
                for m, endpos in zip(inline, [m.start() for m in inline[1:]] + [b])
            ]
            status = "pass" if len(values) == n and all(s for _, s in values) else "review"
            result["contributions"] = (
                status,
                f"引言末尾识别到 {len(values)} 条行内编号贡献，目标 {n} 条。",
                [note(pos, v) for pos, v in values],
            )
        elif not target:
            result["contributions"] = (
                "fail",
                "引言末尾未找到贡献列表。",
                [note(intro.start(), intro[3])],
            )
        else:
            items = list(ITEM.finditer(text, target.start(2), target.end(2)))
            values = [
                (item.start(), clean(text[item.end() : nxt]))
                for item, nxt in zip(items, [i.start() for i in items[1:]] + [target.end(2)])
            ]
            n = count("contributions", "count", 3)
            valid = len(items) == n and all(v.strip("{}~ \t") for _, v in values)
            tail = clean(text[target.end() : b])
            status = "pass" if valid and not tail else "fail"
            if not lead or r"\begin" in target[2]:
                status = "review"
            details = [note(at if lead else target.start(), lead or "请确认此列表是否为贡献。")]
            details += [note(pos, v or "空条目") for pos, v in values]
            if tail:
                details.append(note(target.end(), "列表后仍有内容 " + tail))
            result["contributions"] = (
                status,
                f"引言列表共 {len(items)} 项，要求以 {n} 条非空贡献收尾。",
                details,
            )

    k = count("second_section", "number", 2)
    related = next((h for h in heads if matches(RELATED, h[3])), None)
    if len(numbered) >= k:
        sec = numbered[k - 1]
        subs = [h for h in heads if sec.end() <= h.start() < boundary(sec)]
        topics = [h for h in subs if matches(SETUP + "|" + RELATED, h[3])]
        titles = " ".join(h[3] for h in topics or [sec])
        setup, work = matches(SETUP, titles), matches(RELATED, titles)
        ok = setup and work and setup.start() < work.start()
        status = ("pass" if topics else "review") if ok else "fail"
        result["second_section"] = (
            status,
            f"第 {k} 节应依次包含问题设定和相关工作。",
            [note(h.start(), h[3]) for h in [sec] + topics],
        )
        related = next((h for h in topics if matches(RELATED, h[3])), related)
    elif intro and numbered:
        result["second_section"] = (
            "fail",
            f"未找到第 {k} 个编号章节。",
            [note(numbered[-1].start(), numbered[-1][3])],
        )

    if related:
        levels = ["section", "subsection", "subsubsection", "paragraph", "subparagraph"]
        depth = levels.index(related[1])
        limit = next(
            (h.start() for h in heads if h.start() > related.start() and levels.index(h[1]) <= depth),
            stop,
        )
        children = [h for h in heads if related.end() <= h.start() < limit]
        level = min((levels.index(h[1]) for h in children), default=None)
        themes = [(h.start(), h[3]) for h in children if levels.index(h[1]) == level]
        status = "pass"
        if not themes:
            themes = list(paragraphs(text, related.end(), limit))
            status = "review"
        n = count("related", "themes", 3)
        questions = [
            h
            for h in [related] + children
            if re.search(r"[?？]", h[3])
            or re.match(
                r"^(?:how|what|when|why|where|which|who|is|are|do|does|can|should|could)\b|^(?:为什么|如何|是否)",
                clean(h[3]),
                re.I,
            )
        ]
        if questions or not themes or (level is not None and len(themes) != n):
            status = "fail"
        details = [note(pos, title) for pos, title in themes]
        for q in questions:
            details.append(note(q.start(), "问句标题 " + q[3]))
        result["related"] = (
            status,
            f"相关工作识别到 {len(themes)} 个候选主题，目标 {n} 个，发现 {len(questions)} 个问句标题。",
            details or [note(related.start(), related[3])],
        )

    all_statements = list(THEOREM.finditer(text, start, end))
    body = [h for h in all_statements if h.start() < stop]
    if body:
        thms = sum(h[1].lower() in ("theorem", "thm", "定理") for h in body)
        n = count("theory", "core", 2)
        result["theory"] = (
            "pass" if thms == n else "review",
            f"正文有 {thms} 个定理、{len(body) - thms} 个命题，按贡献复核是否适用 {n} 个核心定理的目标。",
            [note(h.start(), text[h.start() : h.end() + 55]) for h in body],
        )
    if all_statements:
        titled = [h for h in all_statements if h[2]]
        result["theorem_titles"] = (
            "fail" if titled else "pass",
            f"含附录共 {len(titled)} 个定理或命题带可选副标题。",
            [note(h.start(), text[h.start() : h.end() + 55]) for h in titled or all_statements],
        )

    experiments = [s for s in sections if matches(EXPERIMENT, s[3])]
    if experiments:
        details, labels, seen = [], [], set()
        status = "pass"
        for s in experiments:
            end = boundary(s)
            markers = [(h.start(), h.end(), clean(h[3])) for h in heads if s.start() <= h.start() < end]
            marks = re.compile(
                r"\\(?:textbf|emph)\{([^{}]+)\}|^[ \t]*(?:" + RQ + r")[^\n]*", re.M | re.I
            )
            markers += [
                (m.start(), m.end(), clean(m[1] or m[0]))
                for m in marks.finditer(text, s.end(), end)
                if not any(a <= m.start() < b for a, b, _ in markers)
            ]
            markers.sort()
            questions = []
            for pos, after, title in markers:
                q = QUESTION.match(title)
                if q and not ANSWER.search(title):
                    questions.append((pos, after, q[1], title))
                    if status == "pass" and (q[1] in seen or not re.search(r"\w", title[q.end() :])):
                        status = "review"
                    seen.add(q[1])
            for i, (pos, after, key, title) in enumerate(questions):
                until = questions[i + 1][0] if i + 1 < len(questions) else end
                labels.append(title)
                details.append(note(pos, title))
                answer = ANSWER.search(text, after, until)
                if (
                    answer
                    and key in answer.groups()
                    and re.search(r"\w", clean(text[answer.end() : until]))
                ):
                    body_start = text[answer.end() : until].lstrip(" .。}:：")
                    details.append(note(answer.start(), f"RQ{key} 回答 {body_start}"))
                elif answer or not text[after:until].strip():
                    status = "fail"
                    details.append(note(pos, f"RQ{key} 答案编号不匹配或内容为空。"))
                else:
                    status = "review" if status == "pass" else status
                    details.append(note(pos, f"请确认 RQ{key} 是否在正文直接作答。"))
        if not labels:
            status = "review" if re.search(RQ, text[experiments[0].start() : stop], re.I) else "fail"
            details = [note(s.start(), s[3]) for s in experiments]
        elif all(re.search(r"ablat|消融", t, re.I) for t in labels):
            status = "review" if status == "pass" else status
            details.append(note(experiments[0].start(), "标题均涉及消融，请复核完整方法的任务比较。"))
        result["rq"] = (
            status,
            f"识别到 {len(labels)} 个研究问题，请复核逐题答案及是否覆盖消融以外的比较。",
            details,
        )
    return result
