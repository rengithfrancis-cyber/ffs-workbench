# Method-notes disclosures (P1-1 part 2, D3) — application 0.70.0

Application **0.70.0**. Backend, engine, API contracts, saved-record formats, reports and JSON exports are **unchanged** — a display-only frontend increment (web/app.js, web/styles.css) completing the owner's 2026-10-17 P1-1/D3 decision ("collapse long explanations, while keeping errors and applicability status visible").

## What changed (display only)

Fourteen long method-introduction paragraphs — the twelve long tool basis notes (through-wall, Level 1, circumferential, LBB, infinite crack, remaining life, weight function, fillet weld, plate-with-hole, ring, nozzle, embedded) plus the COA and fatigue-growth intros — now render as a **one-line method summary** (solution name/family plus the applicability caveat, always visible) followed by a native `<details class="method-notes">` disclosure titled **"Method notes & limitations"** holding the full original text, verbatim. The three already-short basis notes (sphere, plate, bar) are untouched.

**What stays visible, per D3:** the one-line summary with "Applicability is not established", every card-head status chip (NO FFS DISPOSITION, FAD status, stale INPUTS CHANGED), the error banner, result notes, missing-data messages and the applicability counts. Nothing was reworded or removed — the disclosure body is the previous paragraph unchanged. Printed reports are server-rendered and carry their full notes regardless of any screen disclosure state.

## Checks (implementation verification — not an independent review)

- **Browser:** `hole.spec.cjs` asserts the visible one-line caveat, that the disclosure starts closed, opens via **keyboard** (focus + Enter) and click, and reveals the full method text; all existing basis-content assertions (`#lbb-basis` 9E.2.2, `#inf-basis` Eq. 9B.178, `#rg-basis` 9C.83) pass unchanged because text assertions read `textContent`, which includes closed-disclosure content.
- **JavaScript:** 62 unit tests; 9 contracts. **Python:** 565 (no backend change).
- **Full counts and freeze:** see `docs/evidence/disclosure-0700.json`.

## Known limits

- The workspace assessment tab's per-field help paragraphs and the trace tab's "Calculation scope" card are input context and run evidence, not method introductions; they stay visible. Report layout polish is P1-5.
- With P1-1 complete, the owner's remaining order is P1-4 (immutable tool-run records), then Level 3 Method B. Register: EDR-C84.
