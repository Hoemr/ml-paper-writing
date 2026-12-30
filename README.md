# ml-paper-writing

Version 5.2.0. Task-first paper writing with Best-Paper argument design,
function-matched paragraph learning, section-specific craft and scientific checks.
Supports ML/AI, theory and systems papers, complete reference audits, method
diagrams and venue conversion. See [NOTICE](NOTICE) and
[sources](references/sources.md) for provenance and licensing.

## Author preferences and offline checks

Edit [author-preferences.json](author-preferences.json) for personal defaults.
Run `python3 scripts/verify_paper.py --list` to inspect them. The
[offline guide](references/checks/offline.md) covers task scope, PDF checks,
local evidence, status codes and regression tests. The verifier is read-only with respect to manuscript inputs.
Use the [project record](references/checks/project.md) to bind local evidence.
The separate [release command](references/checks/release.md) rebuilds trusted
submission sources locally when authorized. Neither command submits work.

For plots and code see the [Maple Mono examples](references/typography/README.md).
They include local fonts for Matplotlib, LuaLaTeX and XeLaTeX under the
[original license](references/typography/fonts/LICENSE.txt).

## Entry and ownership

Start at [SKILL.md](SKILL.md). Choose the task, read its workflow and load only
the requested section and supporting resources.

The [section entry](SKILL.md#select-the-section) automatically selects chapter
guidance from the requested destination, enclosing headings or excerpt context.
It then adapts the operation to the paragraph's role within that section.

```text
SKILL.md
  → workflow
  → writing principles + argument design + requested section
  → checks and requested deliverable
```

| Resource | Owns |
| --- | --- |
| references/workflows/ | Draft, revise, assess, method figures and complete reference audits |
| references/argument-design.md | Contribution selection, claim/evidence relations and paragraph roles |
| references/writing-principles.md | Integrated Best-Paper writing approach, scientific integrity and task scope |
| references/sections/ | Abstract/title, introduction, related work, method, experiments, discussion, conclusion and systems guidance |
| references/checks/ | Claim calibration, meaning preservation and delivery |
| references/bestpaper/ | Attributed paragraph/move bank, paper cards and corpus resources |
| references/method-figure/ | TikZ construction, visual references and diagram checks |
| scripts/ | Best-Paper helpers, artifact lint, citation lookup and figure QA |
| templates/ | Venue snapshots and conversion instructions |
| evals/ | Realistic task and routing cases for development checks |

## Writing behavior

The [foundational anti-defensive requirement](references/writing-principles.md#foundational-anti-defensive-writing-requirement)
applies across claim selection, organization, drafting, revision, shortening,
experiment presentation and delivery. Best-Paper procedures and chapter guides
implement that requirement while preserving the actual scientific evidence.

Substantive drafting and rewriting follows **match paragraph examples → study
information order and rhythm → write → check scientific meaning**. Read 2–3
function-matched paragraphs for each paragraph being written and reuse selected
sets for shared functions. English Abstract/Introduction rewrites also run the
integrated Best-Paper checker. Local spelling and isolated grammar corrections
use their short path.

The [writing principles](references/writing-principles.md) provide the common
rule entry. Argument design and chapter guides apply that approach to the current
research and section. Each artifact workflow owns its specialized verification.

## Requests and scope

| Request | Result |
| --- | --- |
| 修改引言，让论证更有说服力 | Revised introduction with paragraph-function exemplar learning and meaning checks |
| 方法部分像组件清单，重写一下 | Need → mechanism → justified property, with explicit component relationships |
| 只评价两个版本 | Read-only, source-grounded comparison |
| 画方法示意图 / Figure 1 | Standalone TikZ, PDF/PNG, construction and visual QA |
| 全量修订论文 | Requested whole-manuscript revision and all-entry/all-occurrence reference audit |
| check-ref / 只核查引用 | Complete reference audit with actual identity/support coverage |
| 转成指定会议格式 | Template conversion and current venue checks |

Named passages and sections use partial scope. Full drafts and whole-manuscript
revisions cover the full requested manuscript and citation inventory. Specialized
title retrieval/GEO/trend optimization follows a specific request.

## Installation

Clone the complete repository into `ml-paper-writing/` under the skills directory
read by your agent. Replace `<skills-directory>` with that configured directory.

```text
gh repo clone Hoemr/ml-paper-writing <skills-directory>/ml-paper-writing
```

Keep SKILL.md, references/, scripts/, templates/, LICENSE and NOTICE together.
For cc-Switch-managed installations, place the skill in its managed directory
and use the manager's shared entries for the agents that need it.

## Verify this skill

Use the skill-creator frontmatter validator and check local Markdown links after
reorganization. Run exemplar retrieval and the checker on real section files.
Use [evaluation cases](evals/routing-cases.md) for behavioral assessment, keeping
structural checks and actual model evaluations identifiable.

## License

The original base remains MIT under [LICENSE](LICENSE). Adapted Best-Paper
guidance, scripts and corpus annotations retain CC BY 4.0 attribution under
[NOTICE](NOTICE) and [resource license](references/bestpaper/LICENSE-CC-BY-4.0).
Quoted paper excerpts retain the original authors' rights.
