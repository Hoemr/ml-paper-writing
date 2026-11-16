# Experience 2: method comparisons with a shared pipeline

Use for row-wise or side-by-side comparisons of related algorithms. Expose
their common structure and the field that changes. Keep a detailed overview
of the proposed algorithm in a separate figure when needed.

## Two references, two roles

![User-supplied GRPO and S2L-PO comparison](images/grpo-s2l-po-comparison.png)

This GRPO/S2L-PO image is the **composition and element reference**: aligned
horizontal methods, model boxes, repeated trajectory cells, auxiliary inputs,
signal outputs, and local highlights. Inspect the image before drawing.
Publication and reuse license are unverified; use it to inform original
construction, not as artwork to paste into another manuscript.

The palette reference is the existing
[role-play/judge/moderator example](reference-led-llm.md), retained as
experience 1. An author can choose one image's element grammar and another's
colors. Do not collapse those two requests into a generic pastel style.
Here the role mapping is cream models/rewards, blue trajectory or student
content, pink extra context or teacher content, green operators, lavender
learning signals, dark serif text and fine outlines.

![Accepted shared-pipeline comparison](images/comparison-shared-pipeline.png)

The original example above was accepted after the author rejected a version
that expanded only the proposed method. It illustrates a design decision,
not a performance result or a universal taxonomy of algorithms.

## Match the abstraction before adjusting spacing

Establish this comparison matrix before placing boxes:

| Field | What to establish |
| --- | --- |
| Shared object | The task, prompt, trajectory or decision being compared |
| Interaction unit | Attempts per task, batch positions or another explicit unit |
| Shared spine | For example, policy → trajectory → signal construction → update signal |
| Auxiliary evidence | Group outcomes, reference solution, realized continuation, critic, etc. |
| Changed operation | One accurately named operator per method at this level |
| Output granularity | A trajectory scalar, turn coefficient or token distribution |

Use matched rows and stage columns, comparable box sizes, trajectory geometry,
fonts and connectors. Repetition establishes commonality. Extra attempts should
look like repeated attempts. Aligned rows do not imply equal compute or data access.

**Give each row the same amount of algorithmic detail.** Summarizing a baseline
as one normalization box while expanding all the proposed method's scoring
passes, residuals, aggregation, bounds and probes creates a false visual contrast.
Collapse those internals into one operator, or expand every method when those
internals are the comparison question. Shrinking gaps cannot fix unequal abstraction.

In this case, THiCal's internals become one “Hindsight calibration” operator.
Its own later interaction enters as an auxiliary input, like the reference
solution entering OPSD's self-teacher. The changed source and output carry the
contrast. A fair comparison needs neither a larger hero panel nor a different
silhouette only for the proposed method.

## Use the right object for the changed signal

- **Shared scalar:** repeat the same symbol across the corresponding turns.
  GRPO can change the attempt index between trajectories while keeping its
  scalar shared within a trajectory. State omitted token-dependent KL terms
  when depicting only a terminal-reward baseline component.
- **Turn-specific coefficients:** use the same output cells with labels such
  as `A_1, A_2, A_3, A_4`. Switching only the proposed row to unlabelled height
  bars obscures their common role. Explain when an index denotes attempts in
  one row and turns in another. Separate indices do not guarantee unequal values.
- **Student–teacher distribution discrepancy:** draw both distributions over
  the same illustrative bins, with explicit **Student** and **Teacher** labels.
  Paired bars or aligned curves work. One unlabelled distribution or two
  unexplained colors does not identify the comparison. Do not invent KL values
  or measured probabilities to make the contrast stronger.
- **Auxiliary information:** show a small labeled input entering the changed
  operator. Make its origin traceable. Future context must not appear to enter
  a causal-only scorer; preserve the training/inference information boundary.

Familiar indexed coefficients can be clearer here than a symbol-free overview.
Use notation when it makes the comparison readable; do not apply a zero-equation
overview preference mechanically.

## Link highlights to their evidence and output

When highlighting an early turn, also identify the later turns supplying its
hindsight and the corresponding output coefficient. In the accepted example,
rose links T2 to A2; green groups later T3–T4 and their path to the auxiliary
context. T2 is representative, not a special turn in the algorithm.

An isolated highlight looks arbitrary. Draw the complete relation or omit the
example highlight. Keep adjacent outline strokes visibly separated, including
their line widths rather than only their nominal coordinates.

## Keep takeaways short and preserve accepted objects

Make rightmost annotations short and parallel. Avoid repeating input-box and
output-glyph labels. “Reference-guided distillation” can replace a stack of
“Reference required / Distribution matching.” Distinguish feedback about that
prose column from feedback about the distribution graphic before editing.

A request to simplify one annotation does not authorize removing its useful
distribution glyph. Preserve accepted visual choices during narrow corrections.
After changes, synchronize the caption and the manuscript's included asset;
updating a standalone preview alone does not replace the paper's figure.

## Final comparison checks

1. Can a reader name the shared pipeline before the method-specific labels?
2. Are rows at matched abstraction, with interaction units and each method's
   native output granularity explicit? Different granularities may be the result.
3. Is the changed input, operation and output visible without extra machinery
   only in the proposed row?
4. Do coefficients and distributions identify what is shared and compared?
5. Are example highlights linked to their evidence and corresponding output?
6. Are takeaways parallel, with illustrative values and omissions in the caption?
7. Does the actual manuscript insertion preserve readable labels, arrows,
   outline gaps and mathematical subscripts at print width?

Use the standalone build, geometry/font/glyph checks and independent PNG review
from [figure.md](../workflows/figure.md). A clean mechanical report
cannot establish abstraction parity: ask the reviewer what the rows share and
which field changes.
