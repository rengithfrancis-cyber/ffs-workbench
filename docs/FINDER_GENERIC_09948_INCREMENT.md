# 0.99.48 — Finder: generic words alone (EDR-H89)

Codex reported, from the local app, that searching the assessment finder for **crack** showed "0 found · Nothing in the catalog matches",
and that confirming *Component: Cylinder or pipe* did not recover any result. "cylinder" (74 results) and "KCSCLE1" (exact) worked.
Codex's finding is kept unchanged in `docs/evidence/codex-finder-crack-20261025/`. This increment repairs it. Its tests fail on 0.99.47
(10 failures, 1 error). This is the author's own implementation verification, not independent review
([CODEX_REVIEW_REQUEST_09948.md](CODEX_REVIEW_REQUEST_09948.md)). No calculation changed: engine 0.68.1, inventory 2.0.44 (versions only).

## Cause

`backend/finder.py` treats words such as *crack*, *cracks*, *flaw*, *defect* and *stress* as generic: they name no facet, so they are not
counted as a hit. A query made only of such words therefore had no hit for any entry and skipped every one. The confirmed facts were only
consulted when no words were entered at all. An earlier test (AF-01) asserted the zero result as intended behaviour.

## Rule

| Query | Result |
|---|---|
| Only generic words (after the stop words and the word expansions), with confirmed facts | Exactly the facts-only result: the entries that positively match the confirmed facts |
| Only generic words, no confirmed fact | Every assessment route, startable ones first, with the question that narrows them (component first) |
| Any specific word | Unchanged: ranked by the words; a specific word that matches nothing still finds nothing ("crack xyzzy") |
| Nothing entered | Unchanged: nothing listed yet |

The response carries a `broad` note, shown above the count: "“crack” describes every Part 9 assessment, so it does not narrow the list",
followed by "The results follow your confirmed facts" or "Answer the question or add the component, crack form or orientation to narrow
it". No result is a match: every route still needs its facts confirmed, and the start dialog, applicability and review steps apply as
before. Finder catalog version 1.0.1, recorded in the start provenance.

## Tests

- New `tests/test_finder_generic_09948.py`: crack, cracks, flaw, a crack and other generic-only phrasings list routes with the component
  question; with a confirmed component, crack form or both, "crack" gives the same results as the facts alone; specific words, exact
  identifiers, a non-matching specific word and the empty query are unchanged.
- New browser `tests/browser/finder-generic-09948.spec.cjs`: Home → finder with "crack" lists results with the note and the component
  question; answering *Cylinder or pipe* narrows the list.
- `tests/test_assessment_finder.py` AF-01 now asserts the routes for "crack" instead of zero. `tests/browser/assessment-finder.spec.cjs`
  reads catalog 1.0.1 in the provenance.

## Also in this increment

Codex's review of 0.99.47 ([CODEX_REVIEW_09947.md](CODEX_REVIEW_09947.md)) closed R-71, R-68 and R-60 and reproduced an intermittent
disabled Start in the 0.99.45 R-67 browser test, which filled the start dialog before it had loaded. That test now waits for the dialog and
chooses a new project explicitly, as T42-3 does since 0.99.47.

## Versions

Application 0.99.48; engine 0.68.1 (unchanged); finder catalog 1.0.1; templates 1.1.0 (unchanged); inventory 2.0.44 (statuses
unchanged). No schema change (14).
