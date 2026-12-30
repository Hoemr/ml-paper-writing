# Citation identity and claim support

## Claim coverage

Cite every claim that does not originate in the current paper. Start with the
prose, including captions, tables, footnotes and appendices within scope.

1. Split each sentence into checkable claims. For every external premise,
   background fact, application, borrowed definition or identity, prior method,
   dataset, empirical finding or assertion about a field, place a verified
   citation at the clause it supports. Familiarity does not waive attribution.
   A nearby citation counts only for the claims the source actually establishes.
2. Separate external premises from this paper's contributions. Connect the
   authors' constructions, computations, proofs and measured results to their
   definitions, reasoning or internal evidence. Cite any borrowed premise where
   it enters. Do not assign this paper's numbers to a predecessor.
3. Scan for claims with no source as well as for citations with inadequate
   support. Resolve gaps during authorized drafting or report the exact location
   and missing evidence under [incomplete support](#incomplete-support).
   A clean citation-key check cannot establish claim coverage.

Where a venue forbids citations, keep that passage focused on the paper's own
question, contribution and evidence. Move necessary external claims to a
citation-permitting section and cite them there.

## Add a reference

1. Search a suitable index (Semantic Scholar, OpenAlex, Crossref, arXiv) or an
   official proceedings/publisher page. Match the exact work, not the first
   title-like result. Inspect existing bibliography entries for duplicates.
2. Verify title, complete authors, year, venue/version and DOI or arXiv ID against
   the primary record; corroborate through an independent authoritative record
   when available. Two endpoints of the same provider are not independent sources.
3. Fetch BibTeX from the publisher, proceedings, DOI content negotiation or arXiv
   export. If export is unavailable, transcribe only verified metadata and record
   that fact; missing fields stay missing. Never generate identity from memory.
4. Read the relevant abstract, theorem, method or result before attributing a
   claim. A keyword match establishes neither entailment nor the conditions of
   a result. Metadata verification and claim support are separate checks.
5. Add the entry using existing key/backend conventions, compile the bibliography,
   and check key resolution. Preserve unrelated entries and do not switch a
   venue's natbib/BibTeX stack to biblatex for convenience.

Use available web/API tools; no particular connector or Python dependency is
required. Provider quotas and authentication change: consult current official
API documentation if relevant instead of trusting stored rate-limit numbers.

## Venue-specific citation presentation

For STOC 2027, read the [venue guide](venues/stoc2027.md) before changing the
bibliography style or author mentions. It covers linked references, avoiding
"et al." in citation prose, recommended alpha/alphaurl labels for submission,
and the separate ACM proceedings requirements. These presentation changes do
not alter reference identity, author credit or claim support.

## Incomplete support

If identity is uncertain, omit the invented citation and leave an explicit
`[CITATION NEEDED]` drafting marker or author note. If identity is verified but
support is unclear, narrow the claim or flag the exact passage requiring review.
Report which checks succeeded, which failed and what source would resolve them.
Do not put fabricated placeholder keys into a bibliography to make it compile.

Do not silently replace a preprint with a later paper: check that the cited
result and author/version metadata still match. Preserve needed self-citations
and apply the venue's anonymization rules rather than deleting relevant work.

## Protect support during rewriting

Distinguish writing exemplars, scientific support, and current venue policy.
A well-written paper is not automatically evidence for this manuscript's claim;
a published example is not a current author-instructions document.

For a compound claim, identify which source supports which proposition and under
what setting. Avoid bundled citations of three or more works at the end of a
clause when the clause enumerates distinct methods, datasets, benchmarks or
phenomena; split each citation to follow the specific item it supports (for
example, `GSM8K~\citep{...}, MATH-Hard~\citep{...}` or
`pair quality~\citep{...}, corpus mixtures~\citep{...}`), preserving all
references while keeping attribution one-to-one. Cite original methods,
datasets, direct predecessors and necessary older work rather than replacing
them to meet a recency or prestige quota. This paper's measured effects come
from its own results, not an external mechanism paper.

After splitting a sentence, shortening an abstract or moving a paragraph, check
that citations still attach to the same claims. A joint citation after a
semicolon can appear to support only the last sentence after a split. Reassign
support only after checking the relevant source passages. Citation counts and
unchanged keys alone do not establish unchanged attribution.

For renumbering or source updates, synchronize actual affected body, caption,
appendix and requested language versions. Identify an old review's reference by
title/DOI rather than assuming its old number is current. Preserve citation
manager fields and the manuscript's bibliography backend.

## Existing-reference audits

Use the built-in [reference-audit.md](workflows/reference-audit.md) for full-paper work
and requested existing-reference audits. It owns inventory, complete coverage,
identity verification, claim-support assessment and the audit report. Reuse
evidence gathered when adding references; do not run duplicate audits.

For full drafting/revision, audit the final manuscript's complete bibliography
and every citation occurrence, including retained references. Verified corrections
may be implemented under the writing task's existing edit scope, then recheck
affected entries and occurrences. A stand-alone audit remains read-only.
Local edits check all claims in the edited passage and directly affected
references, without expanding to a full bibliography audit. An explicit
user exclusion takes precedence and is recorded in coverage.

Official API links and source provenance live in [sources.md](sources.md).
