---
name: ml-paper-writing
description: Draft, substantially revise or assess ML/AI, theory and systems papers from research evidence. Includes formal mathematical proof writing and review, section editing, check-ref citation audits, method diagrams and venue conversion. Applies the author’s writing preferences and checks manuscripts offline. Use for 论文写作、改稿、个人规范核验、论文图表与结果溯源、PDF 排版与寡行检查、匿名投稿包验收.
license: MIT base; CC BY 4.0 adapted Best-Paper material; SIL OFL 1.1 Maple Mono (see NOTICE)
metadata:
  version: 5.2.0
  author: Orchestra Research; personal workflow revision
---

# ML paper writing

Deliver the requested paper text or artifact. Build a persuasive, evidence-backed
story around the central contribution using the integrated Best-Paper approach.

## Apply the author’s preferences on entry and on delivery

Read [author-preferences.json](author-preferences.json) before editing. It owns
the personal defaults for structure, theory, experiments, citations, wording
and layout. Apply the relevant rules within the requested scope. Preserve
truth, evidence, explicit instructions and required venue constraints. A general
style example never overrides an applicable author rule. Retain a pre-edit
copy with its dependencies for revision checks.

Use the [offline procedure](references/checks/offline.md) on the actual final
artifact. Run `python3 scripts/verify_paper.py --list` from this skill directory
to see the active rules. Invoke the checker on the source for LaTeX work.
For figures, tables, displayed math and inline code, include the applicable
[layout checks](references/checks/offline.md#成稿对象复核) on the rendered pages.
Check the same rules directly for other formats and disclose unavailable
automation. A review request remains read-only. No online research is needed
to run these checks. Unverified source support remains open.

Before changing names, evidence or figures, reuse the project's [local record](references/checks/project.md).
Trace each change through definitions, experimental protocols, figures, tables,
supplement and delivery files. For a narrow edit, check the affected objects
and pages. For a full revision, inspect every applicable review item. Keep
unresolved work visible. Only describe a LaTeX submission bundle as verified
after the [release check](references/checks/release.md) issues its receipt.
Drafts and PDF-only requests keep their requested format and scope.

For story reconstruction or theoretical exploration, use the installed
`paper-story-polishing-2026` case library when appropriate. Load only the
relevant paradigm and case material. Reuse this workflow for writing and final
checks so the same governing preferences apply from either entry.

**Cite every claim that does not originate in this paper.** In the requested
scope, check claims even when they contain no citation. Place verified sources
next to the claims they support. Follow the [claim coverage rule](references/citation-workflow.md#claim-coverage)
for background, applications, prior results and mixed claims.

Apply the [foundational anti-defensive requirement](references/writing-principles.md#foundational-anti-defensive-writing-requirement)
throughout every writing decision, including claim selection, organization,
drafting, revision, shortening, experiment presentation and final review.

Whenever drafting, deriving, reorganizing, or reviewing a formal mathematical
proof, read and apply [Formal proof structure](references/sections/method-writing.md#formal-proof-structure)
and check the proof against it before delivery. This is required regardless of
the selected workflow or section, including standalone and appendix-only proofs.

## Choose the task

Choose one primary row from the user's request. Read that workflow, identify
the target section and paragraph role below, and read the matching section guide.
Each workflow links to its required instructions and completion conditions.

| User request | Read and execute |
| --- | --- |
| Draft from research materials, 写初稿 | [Draft](references/workflows/draft.md) |
| Rewrite, polish, reorganize, 修改论文、润色、重写引言 | [Revise](references/workflows/revise.md) |
| Diagnose quality, compare drafts, 评价、比较版本 | [Assess](references/workflows/assess.md) |
| Figures, plots, Figure 1, 方法示意图、改图、数据图 | [Figure workflow](references/workflows/figure.md) |
| Check-ref, verify references, 核查引用 | [Reference audit](references/workflows/reference-audit.md) |
| Venue conversion, template or submission preparation, 转格式 | [Template workflow](templates/README.md) and [venue checks](references/checklists.md) |
| Explicit retrieval/GEO/title-discovery optimization | [Title optimization](references/title-optimization.md) |

Mixed requests execute the needed artifact workflows alongside the primary one.
Use partial scope for a named passage or section. A complete draft or
whole-manuscript revision uses full scope. Infer language and current sources
from the user's materials.

## Select the section

Resolve this automatically from the requested edit and manuscript context.
Privately identify **section → paragraph job → requested improvement → guide**.

1. Use the user's intended destination section when one is specified. Otherwise
   inspect the enclosing heading/subheading, source file and adjacent paragraphs.
2. For an unlabeled excerpt, infer its role from the surrounding argument and
   content. A sufficient local context supports proceeding directly. State a
   brief working assumption when the section remains ambiguous and affects the edit.
3. For a multi-section edit, assign each passage its own guide and synchronize
   the directly affected interfaces. A combined Results/Discussion section can
   use both guides for the respective paragraph jobs.
4. For substantive edits, read the selected guide's procedure, examples and
   completion checks. Tailor detail, evidence and rhythm to the paragraph's role
   inside that section. Isolated grammar corrections use the local workflow path.

| Located or requested section | Writing job to adapt to | Detailed guide |
| --- | --- | --- |
| Title/Abstract、标题/摘要 | Select the central advance, concise mechanism and headline evidence | [Abstract and title](references/sections/abstract-and-title.md) |
| Introduction、引言 | Earn the gap, motivate the idea, position the closest work and establish promises | [Introduction](references/sections/introduction.md) |
| Related Work、相关工作 | Organize technical relationships and attribute the precise distinction | [Related work](references/sections/related-work.md) |
| Method/Theory、方法/理论 | Explain the mechanism, equations, assumptions and justified properties | [Method](references/sections/method-writing.md) |
| Experiments/Results、实验/结果 | Make comparisons interpretable and connect findings to the paper's questions | [Experiments and results](references/sections/experiments-results.md) |
| Discussion/Limitations、讨论/局限 | Interpret consequences, competing explanations and scope | [Discussion](references/sections/discussion.md) |
| Conclusion、结论 | Close the opening promise with the supported answer and consequence | [Conclusion](references/sections/conclusion.md) |
| Systems paper、系统论文 | Also connect workload, bottleneck, implementation and end-to-end evaluation | [Systems guidance](references/sections/systems-conferences.md) |

A mechanism preview within Introduction uses the introduction guide and the
paragraph's motivating role. A mechanism definition within Method uses the
method guide and its reproducibility requirements. Likewise, a result in an
abstract selects headline evidence, while its Results paragraph explains the
comparison and readout. Match exemplars to this specific paragraph job.

## Instruction ownership

| Question | Single owner |
| --- | --- |
| What to read, do and deliver for this task? | Selected workflow |
| What writing approach, factual limits and task scope apply? | [Writing principles](references/writing-principles.md) |
| How should the paper's argument work? | [Argument design](references/argument-design.md) |
| How is a particular section written? | Selected section guide |
| Did the edit preserve meaning and finish the task? | [Meaning check](references/checks/meaning-equivalence.md) and [delivery](references/checks/delivery.md) |

Use the integrated [writing principles](references/writing-principles.md) as
the common rule entry. Argument design and section guides apply those principles
to their specific tasks. Explicit author and current venue requirements govern
the requested artifact. The selected figure workflow owns diagram QA.
For Python or TeX plots and literal code, consult the optional
[typography examples](references/typography/README.md) and the suggestion
in `results.displays`. Keep font choice separate from figure correctness.

For substantive drafting or rewriting, execute the full path
**match paragraph exemplars → study information order and rhythm → write →
check scientific meaning**. The selected workflow supplies the actual commands.
A spelling or isolated grammar correction uses its local path.

Supporting resources have specific uses. [Evidence](references/evidence-workflow.md)
traces changed sources, [citations](references/citation-workflow.md) verifies source
support, [artifact conventions](references/style-conventions.md) cover notation,
tables, captions and rendered layout, and [algorithms](references/algorithms.md) covers pseudocode.
Read them when the requested artifact needs them.
