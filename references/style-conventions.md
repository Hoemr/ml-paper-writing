# Style conventions, organised by artifact

These are artifact-specific defaults from revision work. Preserve the paper's
scientific meaning and established notation; follow explicit user and official
venue requirements when they differ. Check evidence and layout rather than
claiming that a stylistic pattern identifies machine-generated writing.

The organising principle behind all of them: **the paper reports what was done
and why it is true.** It is not an audit log, and it does not argue with itself.

---

## Notation

- **One scheme, declared once.** Sets and spaces in script capitals (`\mathcal F`),
  vectors in bold roman (`\vx`, `\vy`), scalars in lowercase italic, operators
  upright (`\mathrm{crit}`, `\mathrm{Var}`). Put the declarations in one file and
  treat it as the authority.
- Avoid ambiguous notation collisions. Case distinctions are acceptable when
  conventional and clearly defined; do not rename established symbols casually.
- **Avoid unnecessary single-use intermediate variables.** Inline a quantity
  used once when doing so improves readability. Keep a named intermediate if it
  clarifies a complex expression or a meaningful mathematical role. Check this
  mechanically: list every symbol in the notation table and count its uses
  outside the table; anything at zero should not be in the table at all.
- **Reuse one family for related objects.** A quantity and its sampled
  realisation should be `M_u` and `M_{u_t}`, not `M_u` and `M_{\tilde c_t}`.
- **Define at first use, then index.** Every symbol is defined where it first
  appears *in the body*; the appendix carries the complete table and the problem
  setup points at it.

## Cross-references

- When compatible with the venue and existing source, use `\cref`/`\Cref` with abbreviated names — `Fig.`/`Figs.`, `Tab.`/`Tabs.`,
  `Sec.`/`Secs.`, `Eq.`/`Eqs.` — so the manual `Table~`/`Section~` prefix
  disappears and the plural adds an "s".
- **cleveref's appendix detection keys off chapter counters.** In an
  article-class document, `\cref` to an appendix `\section` prints "section B.3".
  Supply the appendix wording explicitly — e.g.
  `\newcommand{\appref}[1]{appendix~\labelcref{#1}}` — for every appendix-section
  reference. Verify by compiling a two-page probe, not by assuming.
- **Merge multi-key references** into one call (`\cref{a,b,c}` → "tabs. 1, 2 and
  3") and keep the keys in ascending printed order, or the reader sees
  "tables 2, 4 and 3".
- Keep cross-reference formatting consistent; explicit references may be needed
  for special objects or venue restrictions.

## Tables

Apply `layout.table_layout` to every table, including the appendix. Compare the
printed size of table bodies side by side. A shared `\small` can yield different
sizes after `\resizebox`. Prefer reflowing headers and adjusting `\tabcolsep`
before scaling. For a full measure, use `\linewidth` within the float, e.g.
`\begin{tabular*}{\linewidth}{@{\extracolsep{\fill}}lrrrr@{}}`. Compare the
ends of the top and bottom rules with the surrounding text edges. Keep a
deliberately narrow table centered if stretching it would obscure the grouping.

For adjacent grouped headers spanning columns 2–3 and 4–5, use
`\cmidrule(lr){2-3}\cmidrule(lr){4-5}` with `booktabs` when permitted.
Check both spans against the labels and data, counting the stub column.
Do not add grouping rules to a simple header.

For the main comparison, apply the ranking and highlighting rules in
[author preferences](../author-preferences.json). Verify metric directions,
ties, eligible rows, the actual primary numbers and the rendered colors.

- **Capitalise prose header cells.** "Stage", "Consumed", "Avg. 7-bench" — not
  "stage", "consumed". Apply to appendix tables too, while retaining mathematical
  symbols and case-sensitive dataset or split identifiers.
- **Use one spelling for configuration names inside tables and figures.** If the baseline
  is "Ordinary DPO" in a table, it is "Ordinary DPO" everywhere in tables and
  figures; lowercase is fine only in running prose.
- Report uncertainty with its sampling unit and method. Evaluation standard
  errors and training-seed variability answer different questions. Prefer paired
  differences when paired observations exist; do not invent tests from summaries.
- **Exact numbers live in tables; a figure may replace a table, not duplicate
  it.** When a figure already carries every number a table carries, move the
  table to the appendix.
- **Never leave an overfull table.** Wrap long text columns in
  `>{\raggedright\arraybackslash}p{...}`, shorten headers, or reduce
  `\tabcolsep`. An unbreakable multi-centimetre cell (a macro, a long
  `\mbox`) silently pushes tables past the margin.
- **Prefer single-column tables when they fit cleanly.** When a wide table can
  be reorganized into a single column (`table`) without losing precision—for
  example, by stacking model or corpus blocks under group header rows
  (`\rowcolor{...}\multicolumn{...}`)—prefer single-column layout over `table*`
  to save vertical space and allow side-by-side placement with adjacent floats.
- Select columns relevant to the stated claim, retaining adverse evidence and
  controls necessary to judge it. Move supporting detail without hiding it.

## Mathematical statements

Apply `layout.equation_layout` at final column width. Leave room for the
number on its intended row. If it shifts down or touches the expression,
break before a complete term. In `align` put `&` before the relation and
indent a continuation at the same alignment point. For example, with one
number for the whole expression,

```latex
\begin{align}
  L(\theta) &= L_{\mathrm{data}}(\theta)
              + \lambda R(\theta) \notag\\
            &\quad {}+ \beta D(\theta). \label{eq:loss}
\end{align}
```

Keep a sign with its term, a coefficient with its factor, and function
arguments, fractions and indexed expressions intact. Use `aligned` or
`split` inside `equation` when that preserves a shared number. Verify the
printed tags, labels and references after reflow. Preserve unnumbered math.

- Apply the [math rules](../author-preferences.json) to theorem hierarchy,
  titles and notation. Explain a result in the preceding prose and state the
  necessary conditions and conclusion within its formal statement.
- Distinguish an established identity from the paper's new construction. A
  bounded coefficient does not by itself prove optimizer stability or causal
  credit assignment.

## Figures

For plotted labels, numeric ticks and literal code, the [typography guide](typography/README.md)
shows how to try the author’s optional font preference. Preserve the venue's
body and math conventions. Check the exported PDF at its actual column width.

- Method schematics and their captions: [figure.md](workflows/figure.md)
  owns the built-in construction and QA workflow, with supporting resources in
  `method-figure/`.
- Measured plots: use the relevant plotting skill (such as `$nature-figure`)
  when available. Preserve data and uncertainty, label units and comparisons,
  and follow the venue's caption style. A mechanism diagram need not invent
  numerical results to earn its place.

For each figure and table apply the [visible-label checks](checks/displays.md).
Verify ownership, direction or target in the rendered artifact. Descriptive axes
only need their meaning and units. For comparisons, check that the legend
actually links to each relevant mark. Test contrast, final-size math and spacing
on the page. Remove unused margins before shrinking content.

### Experimental captions and appendix interfaces

Experimental figures and their captions also need semantic checks. Identify
each panel as a schematic, observation, estimate or model diagnostic. Define
the actual metric, units, groups, n, independent unit, error bars/intervals and
statistical comparison where applicable. A statistical sentence must not appear
to apply to a schematic or a panel that uses a different population.

Check the drawn quantity against source data, body, methods and appendix.
Distinguish training-seed variation from evaluation uncertainty and computational
repetition from independent model training. Captions help a reader interpret
the evidence; Results reports findings and Discussion interprets them. Preserve
necessary scope without inserting an anticipatory rebuttal into every caption.

When moving material to the appendix, retain unique definitions and a usable
main-text entry point. Use [evidence-workflow.md](evidence-workflow.md) for source
changes and renumbering. Experimental plots do not inherit the TikZ construction
gate for method schematics.

## Algorithms

- Aim for about 20 numbered lines in a main-text overview. `algorithmic` spends a line number on `\FOR`,
  `\ENDIF` and `\ENDFOR` as well as on `\STATE`, unless it is loaded with the
  `noend` option. Past 20, review whether material belongs in prose or an appendix
  listing rather than treating the target as a hard limit.
- **Every line is one operation, in the imperative.** No subordinate clauses, no
  `\emph`, no definition smuggled into a step. "Set $\bar\kappa_t\gets0$ and skip
  the row" is a conditional written as a clause; give it `\IF`/`\ELSE`.
- **A step is an operation; a definition is not a step.** Moving a symbol's
  definition into a numbered line makes the reader spend two steps learning
  vocabulary before reaching an operation. Definitions go in the block's header
  run, in `\REQUIRE`, or in the notation table, and once only.
- **The listing states the order; the method defines the computations.** Link
  scientific scores, credit rules, and objectives to their numbered equations or
  explicit helper definitions rather than re-deriving them. Ordinary operations
  such as sampling, verifying, and freezing a snapshot need no separate equation.
  Every consequential operation must agree with the method description; an
  unnumbered operation is not itself evidence of fabrication.
- **Name the sub-computations; do not expand them.** A helper needing more than
  two lines, or used twice, gets a name. SimSiam's loss is a named `D(p,z)` under
  the loop rather than ten inlined lines. Fuse a guard into the condition it
  guards, and collapse a loop whose body is one formula into a step over the
  loop index: nesting can read as an implementation transcript. A block over the
  suggested budget because of several `\ENDIF`s deserves a compaction review,
  while necessary branches take precedence over the suggested line count.
- **Setup outside the loop, work inside it, the update as one line.**
- Concision is about conceptual operations, not squeezing implementation detail
  onto fewer lines. Move chunk precision, storage layout, replay assertions, and
  explanatory prose to a referenced implementation paragraph. Retain scientific
  invariants such as frozen scoring, gradient boundaries, masking, and baseline
  update order in the listing or its immediately adjacent setup.
- **Caption titles the listing, it does not summarise it.** "Pseudocode of MoCo
  in a PyTorch-like style" names the artifact and stops. A caption that restates
  the steps is a second abstract.
- If a readable listing needs more space, use a named helper, an appendix
  listing, or prose as appropriate. Do not omit necessary branches to meet a
  line budget. Examples in algorithms.md are examples, not venue mandates.
- **Audit mechanically, then trace by hand.** Check consequential operations
  against the method section in order. An unsupported scientific computation
  requires correction; explanatory method prose need not become a numbered step.
  See [algorithms.md](algorithms.md) for the two reference blocks, the LaTeX
  recipes for `algorithmic`/`algpseudocode`/`algorithm2e`, and
  `scripts/audit_pseudocode.py`.

## Layout and hierarchy

- For `layout.texttt`, inspect line endings on both sides of each inline
  `\texttt`, including captions and cells. A long literal can push past the
  margin or stretch the preceding line. Rephrase nearby prose or place
  `\allowbreak` after an existing separator, e.g. `\texttt{src/\allowbreak model.py}`.
  Check the printed literal for unintended spaces, hyphens or changed spelling.
- **Keep section hierarchy shallow.** Avoid `\subsubsection` in standard
  conference papers; use `\paragraph` or `\itemize` instead.
- Apply the [author's layout rules](../author-preferences.json) to the rendered
  PDF. Run the [offline checks](checks/offline.md), inspect each affected column
  and review the following pages until pagination stabilizes. Distinguish
  short tails, lines stranded across boundaries and stretched float spacing.
  Rephrase or reposition floats without changing the submission template.
- **Keep short display blocks intact.** Wrap inline prompt excerpts, rubric
  templates or short rule quotes in `minipage` (or a compact two-column box in
  the appendix) so they do not split awkwardly across a column break.

## Prose authority

Use [writing principles](writing-principles.md) for prose and punctuation, and the
selected section guide for its information structure. This file owns notation,
cross-references, tables, captions, algorithms and layout checks.

## The verification loop

1. After any bulk edit, rebuild and compare the **Overfull count** against the
   previous build. A regression there is a defect, not a warning.
2. After adding references, rebuild with `bibtex` and confirm every new key
   resolves in the `.bbl` and that the log reports no undefined citations.
3. For citation identity, metadata, support and failure handling, follow only
   [citation-workflow.md](citation-workflow.md). Check consistency of the changed
   claims across abstract, body, figures and conclusion.
4. Render all pages for a full revision, or all pages affected by a local
   edit, including later pages that reflow. Inspect at readable size for column overlap, line
   numbers crossing text, clipped equations, and replacement glyphs. Inspect
   source encoding separately: layout collisions can look like corrupted text.
   Full-width displays inserted into line-numbered two-column proofs deserve
   particular care; prefer column-width aligned derivations when they fit.
