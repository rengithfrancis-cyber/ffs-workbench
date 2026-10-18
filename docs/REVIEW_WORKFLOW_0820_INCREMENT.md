# Engineering review states and sign-off, register triage — application 0.82.0

Application **0.82.0**, engine 0.36.0 (unchanged), **workspace schema 6**, coverage inventory 1.56.0. Second increment of
[PRODUCT_LEVERS_PLAN.md](PRODUCT_LEVERS_PLAN.md) (owner: "go ahead"). Two defaults taken because the owner did not choose:
the reviewer is a typed name and role until the local accounts of 0.84.0, and an unaccepted report prints with a mark rather
than being blocked (blocking belongs to the policy layer of 0.85.0).

## What changed

### Register triage (docs/EDR_TRIAGE.md; postmortem action 2)

Every register entry is classed as an interpretation, an enforced limit, an omission or superseded. Eleven omission groups
remain open, each with its product flag today, its roadmap version and the owner decision it needs; fourteen earlier
omissions are recorded as superseded by 0.77.0–0.80.0.

### Review events (backend/reviews.py, storage schema 6; EDR-H19)

- An append-only `reviews` table (insert-only triggers) holds review events for saved runs, tool runs and studies: state
  (*submitted*, *reviewed*, *returned*, *accepted*), reviewer name and role, notes, and a disposition per open review flag
  (*accepted as is*, *justified* with a note, *needs change* with a note). The latest event is the record's review state; the
  record itself never changes (its payload is byte-identical before and after).
- Rules: acceptance needs every open flag dispositioned and none marked *needs change*; a *needs change* disposition returns
  the record. Flags come from 0.81.0 for saved runs; tool runs and studies carry none yet.
- API: `GET /api/reviews/{type}/{id}` (current state, history, open flags) and `POST /api/reviews/{type}/{id}`; the saved-run
  list carries `review_state`.

### Reports

Every engineering and project report page footer carries the mark — UNREVIEWED, SUBMITTED FOR REVIEW, REVIEWED (not
accepted), RETURNED FOR CHANGES, or ACCEPTED by name, role and date — next to the prototype notice, which stays. The flaw
section gains an Engineering Review band (state, reviewer, events, notes, dispositions) after the results summary; the project
cover counts accepted flaw records. The run, tool-run and study reports print a review line under the title. The
application's disposition remains "not evaluated" in every case.

### Web form

An Engineering review card on a saved run (Basis & revisions), a tool-run record and a saved study: current state, history,
and a form with the outcome, reviewer, notes and one disposition per open flag; server refusals show inline. The sidebar
badge shows the review state beside the flag count.

## Checks (implementation verification — not an independent review)

- `tests/test_reviews.py` (3): disposition rules; the lifecycle on a saved run (refused acceptance, return with a needs-change
  disposition, acceptance of a clean run, unchanged payload, footer marks in the engineering, run and project reports, 404s);
  tool-run and study reviews, schema 6 and the append-only triggers.
- Browser `review.spec.cjs`: refused acceptance shown inline, dispositions, acceptance, sidebar state, report mark.
- Python 640, JavaScript 62, contracts 9, browser 122 on the final tree. See `docs/evidence/reviews-0820.json`.

## Next in the plan

0.83.0 comments on records anchored to report steps; 0.84.0 local identity with roles and an audit log.
