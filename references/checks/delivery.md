# Verify and deliver

Read [writing principles](../writing-principles.md) for the writing approach,
scientific integrity and task coverage. Execute the checks applicable to the requested artifact.

## Offline author checks

Run the [offline procedure](offline.md) on the final files, including the
[actual rendered layout](../style-conventions.md#layout-and-hierarchy) when
applicable. Recheck after fixes. Retain the report and evidence for the
current version. A style score, a successful build or a clean list of keys
cannot replace semantic review. Keep a partial check explicitly scoped.

For a submission bundle follow [release verification](release.md). Identify
the reviewed PDF and source archive by the receipt hashes. A changed file
reopens the affected checks. Keep review records and excluded artifacts
outside the submitted files. If a check is pending, label the deliverable
as a draft and keep the previously verified version intact.

## Best-Paper prose check

For a substantive English Abstract/Introduction draft or rewrite, run

```text
python3 <skill-root>/scripts/bestpaper/check_draft.py abstract.tex introduction.tex
```

Pass the actual separate section files, or a Markdown file with Abstract and
Introduction headings. The inherited parser reads the given files directly.
Inspect what it extracted when macros or section organization affect coverage.
For Chinese prose, apply the expression and meaning checks in the target language.

Fix each genuine ERROR, review each WARN against the rendered text or paragraph,
and record justified exceptions briefly in the existing author note. Use NOTE
findings to improve supported emphasis and rhythm. Preserve formal statements,
literal quotations, technical identities and strong pivots when triaging a
lexical match. The checker provides mechanical evidence of its own coverage.

## Artifact and scientific checks

Audit the requested scope and directly affected interfaces. Record the actual
sections, tables, algorithms, symbols and citation points checked.

| Gate | Check when applicable |
| --- | --- |
| Argument and scientific meaning | Trace each material claim to evidence or an exact query using the [meaning check](meaning-equivalence.md). |
| Foundational anti-defensive writing | Apply the [foundational requirement](../writing-principles.md#foundational-anti-defensive-writing-requirement) across the requested scope. Check strength-centered selection, experiment roles, unsolicited objections, self-undermining and the ending. |
| Best-Paper writing | Check paragraph progression, function-matched exemplar use, information order, confident supported claims and sentence rhythm. |
| Section quality and voice | Check each section against its detailed guide and the [expression rules](../writing-principles.md). |
| Cross-component consistency | Changed claims agree with methods, equations, algorithms, figures, captions, tables, appendix and requested languages. |
| Citations | Scan the requested text for [uncited external claims](../citation-workflow.md#claim-coverage) before checking existing citations. Confirm claim-level support and record remaining gaps by location. Full scope uses the [reference audit](../workflows/reference-audit.md). |
| Source and layout | Compile affected LaTeX, resolve citations/references and overflow, and inspect final-size renders including affected appendix pages. |
| Figures and tables | Use the [figure workflow](../workflows/figure.md), check [visible labels](displays.md), and bind each measured panel and comparison to [actual records](results.md). Apply the TikZ checks only to TikZ. |
| Artifact lint | For edited LaTeX run `python3 <skill-root>/scripts/lint_style.py <files> [--bib refs.bib] [--log main.log]` and triage findings under the current expression rules. |

For a full manuscript or prose rewrite, use fresh-context review when delegation
is available and permitted. Supply the applicable rules, text and necessary
evidence, and have the reviewer report concrete violations. For single-agent
work, perform a separate self-review and identify it accurately. A spot
correction uses local checks. Method figures follow their dedicated visual QA.

Record coverage, findings and resolutions in the existing author note. Deliver
a compact audit table for full-paper work and a short verification note for a
small edit. Label inapplicable and unperformed checks accurately. Select the
checks matching the actual artifact.

Deliver the requested components and necessary corrections with exact remaining
source queries. Follow the execution scope in [scientific integrity](../writing-principles.md#scientific-integrity).
