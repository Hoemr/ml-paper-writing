# Draft from research materials

Use for a new draft, a new section or completing a manuscript from research
materials. Deliver the requested supported prose and files.

Reuse the [project record](../checks/project.md) when available. Settle
canonical terms, symbols, comparison units and figure sources as they arise.
Link draft claims to the actual results. Keep a draft with open checks clearly
identified until the corresponding evidence can be verified.

## Read for this task

Read [writing principles](../writing-principles.md),
[argument design](../argument-design.md) and the detailed section guides selected
through the [section entry](../../SKILL.md#select-the-section). Choose each target
section from the requested deliverable and assign each paragraph its local job.
Use [research routes](../research-routes.md) to select the argument and exemplar type.

## Execute

1. Read the current research, evidence and author decisions. Recover the central
   claim and exact missing facts. Ask once for consequential gaps and complete
   independent supported material.
2. Select the research route and sketch paragraph messages. For a full draft,
   sketch Abstract and Introduction first, then connect the requested body
   sections, proofs, figures and results through the same evidence map.
   Apply the [foundational anti-defensive requirement](../writing-principles.md#foundational-anti-defensive-writing-requirement)
   when selecting the central value, comparison frame and experiment roles.
3. Retrieve 2–3 function-matched examples for each target paragraph. Reuse a
   selected set for paragraphs sharing the same function. Use the commands below,
   replacing the skill root with the directory containing SKILL.md.
4. Study the selected examples' information order, evidence placement and short
   pivots. Draft from the current research facts using the section guide and
   expression rules. Set the mechanism detail, evidence density and emphasis by
   the paragraph's role in its section. Keep this analysis internal unless
   planning was requested.
5. Synchronize the abstract/introduction promises with the finished body.
   Complete directly affected captions, appendix definitions and citations.
6. Run the [meaning check](../checks/meaning-equivalence.md) and
   [delivery checks](../checks/delivery.md). Return the draft with exact remaining
   queries and actual verification coverage.

## Retrieve paragraph examples

```text
python3 <skill-root>/scripts/bestpaper/find_exemplars.py --para list
python3 <skill-root>/scripts/bestpaper/find_exemplars.py --para gap --type L1 -n 3
python3 <skill-root>/scripts/bestpaper/find_exemplars.py --para insight --type L1 -n 3
python3 <skill-root>/scripts/bestpaper/find_exemplars.py --para result --type L1 -n 3
```

Select the function from the returned list and the type from research routes.
For example, credit/gap/insight/contrast fit many introduction paragraphs,
mechanism/reason fit method explanations, and result/stance fit findings and
implications. Read a function-matched set for each paragraph being written.
Inspect the printed type when retrieval broadens a sparse match. For Chinese
prose or a type absent from the bank, transfer information relationships and
rhythm in the target language and record any material coverage gap.

## Complete when

- Requested supported sections are written in the authors' voice.
- Paragraph examples were actually read and used for information order/rhythm.
- Major claims have their evidence and consistent wording across the artifact.
- Applicable meaning, citation and artifact checks have completed or a precise
  unresolved dependency is reported with its affected location.
