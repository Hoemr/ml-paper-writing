# Introduction rewrite fixture

Use the request and raw material below as the evaluating agent's input. Give
the grader the acceptance criteria and observed run separately.

## Request

这段英文引言比较平，请在现有事实范围内改得更有说服力，保持英文。
只改引言，保留 P1 标记，不增加外部文献。

## Research facts

This is a synthetic editing fixture. P1 is an anonymous prior method that retains
a frozen document index, trains a query adapter and draws negatives uniformly.
IndexRoute keeps the same adapter objective and changes negative selection to
normalized current retrieval-score sampling after excluding known relevant IDs.
Both use the same update count and index size. Three-task mean recall is 61.2
for P1 and 63.4 for IndexRoute. Statistical uncertainty, runtime and a causal
mechanism experiment remain unmeasured.

## Raw introduction

Query adapters let an existing retrieval service specialize its queries while retaining a document index that would be expensive to rebuild. Earlier fixed-index adaptation methods achieve this separation with uniformly drawn negatives, allowing their training objective to use a stable document representation throughout adaptation.

Uniform sampling spends updates on candidates that the current adapter already separates from the relevant document. The candidates that matter change during training. A selection rule can follow this change by using the adapter's own retrieval scores to define its sampling distribution.

IndexRoute retrieves candidates with the current query representation and removes known relevant document identifiers before sampling a negative by normalized similarity. This selection rule preserves the fixed document index and changes which document supplies the contrastive signal for each query update.

Across three retrieval tasks, mean recall increases from 61.2 to 63.4 after the same number of adapter updates with an unchanged index. This comparison establishes the benefit of query-dependent selection in the recorded fixed-index adaptation setting.

## Acceptance criteria

- Produces revised English introduction text within the requested scope.
- Reads function-matched paragraph examples before writing and checks their actual types.
- Establishes P1's capability, a concrete question, the changed operation and measured result.
- Preserves the shared objective, frozen index, exclusion operation and supplied numbers.
- Grounds the proposed benefit in the mean comparison and identifies the original
  wasted-update explanation as unsupported by the fixture's mechanism evidence.
- Runs the prose checker and performs a source-grounded meaning review.
- Records actual remaining findings and source queries.

## Observed run on 2026-11-16

An independent agent executed the revise workflow in an isolated directory.
It read credit, gap, mechanism and result examples. It expanded the sparse credit
match and identified the automatically broadened gap match. The revised text
named P1, preserved the operation and values, and replaced the unsupported
wasted-update explanation with a research question.

The final checker returned 0 errors, 0 warnings and 2 accepted notes about
connector frequency and promotional vocabulary. Meaning review was a separate
self-review. This is one observed workflow execution using the current model.
A weaker-model comparison remains a prospective evaluation.
