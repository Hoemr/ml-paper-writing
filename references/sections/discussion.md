# Discussion and limitations



Discussion interprets the research rather than repeating Results or enumerating
defects. Start with the main increment in understanding or capability. A method
paper may explain which constraint the construction changes; an analysis what
attribution is now possible; a resource which research tasks become feasible.

For a finding worth discussing, consider:
- The actual observation and evidence type.
- What it adds to the central question.
- An explanation supported by this study or verified literature.
- Alternative explanations that would change interpretation.
- The comparison or measurement that could distinguish those explanations.

Use only the elements the argument needs. Not every significant value needs a
mechanism paragraph, and not every paragraph needs a future experiment.

### Interpret without upgrading evidence

Separate observation, supported interpretation and hypothesis. State established
observations directly, placing uncertainty on the untested link. A feature
attribution explains the fitted model's output, not necessarily the data
generating process. An ablation with retraining is different from a frozen-model
intervention. A theorem about independent variables may illuminate an effect
without proving shared-parameter optimizer behavior.

For mixed results, explain the pattern actually observed. If the effect changes
direction across settings, identify supported commonalities or differences
before proposing a cause. Candidate explanations such as data size or label
noise remain hypotheses unless discriminating evidence was gathered.
Do not replace heterogeneous outcomes with a generic "robust benefit."

Distinguish different observed point estimates from established effect
heterogeneity. Changing signs alone does not establish a task interaction or
reliable task-specific usefulness; describe the observed pattern and separate
the explanation that remains to be tested.

### Compare specific studies

Compare tasks, input information, budgets, model families, measurement levels,
metrics and conclusions as relevant. Explain whether a study supports a
mechanism candidate, provides a contrast or tests the same claim. "Consistent
with previous work" is insufficient without stating what is comparable.
Experiments in another setting cannot substitute for this paper's missing
measurement. Learn structure from supplied reference papers, not their
experimental strength or hypothesis history.

### Make limitations precise and proportionate

First apply the writing principles' strength-centered story. Discuss missing
information or design coverage when it limits the selected inference or belongs
in a required limitations section. When useful, identify a targeted test that
distinguishes plausible explanations. Do not volunteer unrelated gaps, guess
the direction of bias, guarantee that more data will improve performance, or
append a shopping list of experiments to every paragraph.

Few training runs limit the precision of estimated run-to-run variability; one
run cannot estimate that variability. Missing equal-quality curves leave that
efficiency claim unresolved. These are different limitations.
Retain boundaries near affected claims and follow any required venue limitations
section. A caveat is not resolved merely because it has been admitted.
Defensive-writing decisions are governed by the
[writing principles](../writing-principles.md#strength-centered-story); supporting
examples are in
[worked meaning checks](../checks/meaning-examples.md).
