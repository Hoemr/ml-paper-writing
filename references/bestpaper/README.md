# Best-Paper resources and attribution

Source [gulucaptain/Best-Paper-Writing-Skill](https://github.com/gulucaptain/Best-Paper-Writing-Skill),
revision b9eff99a2130bea960ef1050eacf9f40cb792dd4. Initially integrated
2026-10-31 and reorganized 2026-11-16. Copyright (c) 2026 its contributors.
Guidance, original scripts and corpus annotations retain CC BY 4.0. See
[license](LICENSE-CC-BY-4.0), [upstream notice](UPSTREAM-NOTICE.md) and the
[base-skill MIT license](LICENSE-base-skill). Paper excerpts retain the original
authors' copyright and attribution.

## Default writing use

[Argument design](../argument-design.md), [writing principles](../writing-principles.md) and
[research routes](../research-routes.md) apply the integrated Best-Paper approach.
Substantive drafts and revisions read 2–3 function-matched paragraphs before
writing each target paragraph, reusing matching sets when appropriate.
The draft/revise workflows provide the commands and completion conditions.
The scientific-integrity rules preserve fact and inference identity.

The exemplar bank includes paragraph and move JSONL, a phrase bank and five
paper cards. Learn information sequence, evidence placement and rhythm, then
write original text from the current study. For scientific attribution, verify
the original paper and the actual supporting passage.

## Helpers

Run using the actual skill directory containing SKILL.md.

```text
python3 <skill-root>/scripts/bestpaper/find_exemplars.py --para list
python3 <skill-root>/scripts/bestpaper/find_exemplars.py --para gap --type L1 -n 3
python3 <skill-root>/scripts/bestpaper/check_draft.py abstract.tex introduction.tex
python3 <skill-root>/scripts/bestpaper/style_metrics.py abstract.tex introduction.tex
```

The retrieval helper samples when `-n` is given and may broaden a sparse type
match. Inspect the returned type and paragraph function. The checker uses the
original Best-Paper rules with bundled resource paths adapted locally.

## Corpus scope

The supplied style distributions describe 55 English CVPR/ICCV/NeurIPS award
papers from 2021–2025. Five other papers were held out in the source project,
and its figure statistics cover 44 PDFs. Keep these populations identifiable.

Use the upstream distributions as practical English drafting targets and
diagnostics. Inspect the actual paragraph when a warning fires. Chinese prose,
formal theorem statements and different venues need their own language and
artifact interpretation. Report what the helpers actually measured.

## Integration boundaries

The task workflows use Best-Paper paragraph learning and prose checking directly.
The existing evidence record holds claims and figure roles. Existing method-figure
construction/QA, full-scope reference auditing and explicit-only title retrieval
optimization retain their dedicated execution paths. Intake facts come from
the author's current materials and precise missing-fact queries.
