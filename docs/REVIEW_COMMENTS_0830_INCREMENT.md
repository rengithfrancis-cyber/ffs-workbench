# Comments on records — application 0.83.0

Application **0.83.0**, engine 0.36.0 (unchanged), **workspace schema 7**, coverage inventory 1.57.0. Third increment of
[PRODUCT_LEVERS_PLAN.md](PRODUCT_LEVERS_PLAN.md) (owner: "go ahead"). The PE's annotated PDF of 2026-10-17 was the model: a
reviewer marks a step, the author answers, the thread is closed, and the exchange travels with the record. Default taken
because the owner did not choose: the author is a typed name and role until the local accounts of 0.84.0.

## What changed

### Comments (backend/comments.py, storage schema 7; EDR-H20)

- An append-only `comments` table (insert-only triggers) holds comments on saved runs, tool runs and studies: body, author
  name and role, an optional anchor (STEP 1–12 and/or a named section), an optional parent (a reply) or an optional reference
  to an earlier comment it resolves. A resolving comment belongs to the thread it closes. The record payload is byte-identical
  before and after (asserted in the tests).
- Rules: the parent or resolved comment must be on the same record; a comment either replies or resolves, not both; the anchor
  STEP is 1–12; body 1–4000 characters. Refusals return 422; an unknown record or type 404.
- API: `GET /api/comments/{type}/{id}` (comments, threads with replies and resolution, summary of count/threads/open) and
  `POST /api/comments/{type}/{id}`.

### Reports

Every report prints a **Review Comments** appendix when comments exist: thread count and open count, then each thread with its
anchor, author, time, replies and resolution ("Open" or "Resolved by …"). The engineering report places it after the
Engineering Review band; the project report prints it under each flaw; the run, tool-run and study reports print it before the
footer. Comments do not alter review flags, review state or the application's disposition ("not evaluated").
Template versions: engineering report 2.13.0, tool-run report 1.2.0, study report 1.1.0.

### Web form

A Comments card beside the Engineering review card on a saved run (Basis & revisions), a tool-run record and a saved study:
the threads with Reply and Resolve actions, a chip with the open/total count, and a form with the anchor STEP, section, name,
role and body; server refusals show inline.

## Checks (implementation verification — not an independent review)

- `tests/test_comments.py` (3): threading, resolution, anchors and escaping; the full lifecycle on a saved run (comment, reply,
  resolve, appendix in the engineering and run reports, unchanged payload, every refusal); tool-run, study and project-report
  comments, schema 7 and the append-only triggers.
- Browser `comments.spec.cjs`: refused empty comment shown inline, anchored comment, reply, resolve, report appendix, phone width.
- Python 643, JavaScript 62, contracts 9, browser 123 on the final tree. See `docs/evidence/comments-0830.json`.

## Next in the plan

0.84.0 local identity with roles, login and an audit log (comments and reviews then carry the signed-in user); 0.85.0 policy layer.
