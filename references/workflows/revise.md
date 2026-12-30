# Revise an existing manuscript

Use for rewriting, structural improvement, polish or a whole-manuscript revision.
Deliver the revised text within the requested scope.

Use [author preferences](../../author-preferences.json) within scope.
Keep a pre-edit snapshot of the source and local dependencies when revising.
The [offline checks](../checks/offline.md) compare the final revision to that
snapshot. For a local correction check only applicable rules and reflow.

Locate any [project record](../checks/project.md) before changing terminology
or results. Follow renames, exclusions and changed protocols into the appendix,
plots, tables, captions and other deliverables within scope. Reopen affected
reviews after edits. Recheck the entire package for a formal submission.

## Select the path

| Request | Execute |
| --- | --- |
| Spelling, isolated grammar or a precise factual correction | Read local context and its source. Apply the correction and the meaning check. |
| Substantive paragraph, section or full-paper rewrite | Read writing principles, argument design and the section guide. Follow all steps below, including exemplar retrieval. |
| Read-only diagnosis or comparison | Execute [assessment](assess.md). |
| Figure repair or restyle | Execute [figure checks](figure.md). |

## Read for substantive revision

Read [writing principles](../writing-principles.md),
[argument design](../argument-design.md), and the detailed guide selected by
the [section entry](../../SKILL.md#select-the-section). Use the enclosing section
and the paragraph's job to select its instructions. The user can supply the
passage or file directly and the workflow performs this selection.

## Execute

1. Read the current text, adjacent interfaces, result sources and author decisions.
   Locate the target section from the requested destination or enclosing heading.
   For unlabeled excerpts, use adjacent context and content. Identify the actual
   defect and each paragraph's job within that section.
2. Choose the repair from the table below. Preserve effective wording and the
   identity of the research. Rebuild the skeleton when the defect is structural.
   Apply the [foundational anti-defensive requirement](../writing-principles.md#foundational-anti-defensive-writing-requirement)
   when selecting the repair, reframing findings and revising the storyline.
3. Retrieve and read 2–3 function-matched exemplars for each paragraph being
   substantially rewritten. Reuse a selected set for matching functions.
4. Study information order, the transition from old to new information, evidence
   placement and short pivots. Rewrite using the chosen repair and section guide,
   adapting mechanism detail, evidence density and emphasis to that paragraph's
   role. Apply each affected section's guide in a multi-section edit.
5. Compare original → rewrite → evidence using the
   [meaning check](../checks/meaning-equivalence.md). Synchronize affected claims,
   captions, equations and references.
6. Run [delivery checks](../checks/delivery.md), including the Best-Paper checker
   for substantive English Abstract/Introduction edits. Deliver the actual edit,
   reasons for material changes and unresolved source queries.

## Diagnose and repair

| Concrete defect | Repair and detailed owner |
| --- | --- |
| Introduction feels unconvincing | Reconnect credited capability → precise gap/reason → idea → evidence using [Introduction](../sections/introduction.md). |
| Method reads as a component list | Connect each requirement to the mechanism and justified property using [Method](../sections/method-writing.md). |
| Results merely repeat numbers | Put the supported claim first, select decisive evidence and explain its meaning using [Experiments](../sections/experiments-results.md). |
| Prose feels mechanical or choppy | Use function-matched examples, old-to-new information and short pivots under [writing principles](../writing-principles.md). |
| Abstract has too much background or detail | Select task, mechanism and headline evidence using [Abstract](../sections/abstract-and-title.md). |
| Claims disagree across sections | Trace the source and synchronize the actual dependencies using [Evidence](../evidence-workflow.md). |

## Retrieve paragraph examples

```text
python3 <skill-root>/scripts/bestpaper/find_exemplars.py --para list
python3 <skill-root>/scripts/bestpaper/find_exemplars.py --para credit --type L1 -n 3
python3 <skill-root>/scripts/bestpaper/find_exemplars.py --para gap --type L1 -n 3
python3 <skill-root>/scripts/bestpaper/find_exemplars.py --para mechanism --type L1 -n 3
```

Replace the function with the target paragraph's actual job and choose the type
from [research routes](../research-routes.md). Inspect printed matches when a
type is broadened. Learn structure and rhythm, then write original prose from
the current facts. Report a missing exemplar category when it affects coverage.

## Complete when

The diagnosed problem is repaired, the requested revised text is delivered,
the section-specific writing job is fulfilled, the function-matched examples
were read, scientific meaning is checked and directly affected interfaces agree.
A local correction uses its shorter path.
