# 0.99.60 — Plan P3: the printed a/c domain in the saved assessment

On 1 November 2026 Codex restated the remaining scope behind the four partial inventory entries (KCSCLE1/RCSCLE1, KCSCLE2/RCSCLE2):
the saved assessment took 0.03125 ≤ a/c ≤ 1 while the longitudinal calculator took the printed domain, and completion needs the stress
intensity and the reference stress validated together, on both surfaces, across the boundaries, in the saved results, reports and
downstream calculations, not a widened validator. The owner asked for that P3 scope. This is the author's own implementation
verification, not independent review ([CODEX_REVIEW_REQUEST_09960.md](CODEX_REVIEW_REQUEST_09960.md)). Engine 0.68.1 unchanged in
value for every previously accepted input; inventory 2.0.56 (the four entries implemented pending review; no partial entry remains).
Recorded as **EDR-H97**.

## What changed

- **Domain.** The longitudinal semi-elliptical cylinder route (inside and outside, pressure and polynomial) takes 0 < a/c ≤ 2.0:
  Q by Eq. 9B.16 for a > c (`q_factor`, the calculator's); the Table 9B.12/9B.13 rows to 2.0; below 0.03125 the 9B.5.10.2(e) blend of
  the rows with the Table 9B.10 long-flaw values, taken from the calculator's `table_9b_12_13` so the two cannot diverge. The paired
  reference stress is Eq. 9C.85 with c as entered, or Table 9C.2 in a heavy wall, which is tabulated to a/c = 2.0 and has no node below
  0.03125, so a heavy-wall long crack is refused with the table's message. Manual A0/A1 rows are refused below 0.03125 (the blend needs
  the table rows). Beyond 2.0 the run is refused as outside the tables.
- **No global widening.** The a/c ≤ 1 refusal that lived in the shared input schema now lives in the engine, route by route
  (`aspect_guard`): every other route keeps exactly the refusal it was validated with, with the same message.
- **Downstream.** The 9B.14.3 endpoint and 9B.14.4 interior relations take Q and G0/G1 only, so the whole-front evaluation follows
  without change. Crack growth and remaining life cap a/c at the route's limit (2.0 here, 1.0 elsewhere; stop `aspect_limit_a_over_c_2`).
  The limiting-flaw search scales a and c together and is unaffected. The trace names Eq. 9B.16 when it applies; the run carries a
  limitation note for a/c > 1 and for the blend; reports print them.
- **The page** states the route's limits as 0 < a/c ≤ 2.0 while the geometry is typed, says when Eq. 9B.16 or the blend applies, and
  keeps a/c ≤ 1.0 for the circumferential route.

## Verification (author's)

- `tests/test_p3_domain_09960.py`: the engine equals the calculator (K at both endpoints, σref, Q) on ten cells: inside and outside,
  thin and heavy wall, a/c = 1, 1.5, 2.0, exactly 0.03125 and 0.02; continuity of K and Lr across a/c = 1 and across 0.03125 from both
  sides; the refusals (a/c > 2, a heavy-wall long crack, manual rows below 0.03125, a circumferential crack with a > c); the growth cap
  by route; a deep, short crack saved through the API and its report naming Eq. 9B.16.
- `tests/browser/p3-domain-09960.spec.cjs`: a/c = 1.5 and 0.02 run from the page with the limits note, a/c = 2.5 is refused by the note.
- Existing tests updated to the printed domain: two cylinder-table tests, the engine's invalid-geometry case (a/c = 2 is now taken, 2.22
  refused by the engine), the manual-coefficient bounds test (manual rows refused below 0.03125 with their own message; the manual geometry
  binding now accepts a/c to 2.0) and the ledger rule (a curved-front row states either the open P4 work or that the whole front is
  evaluated), and two browser tests (the Verification page's inventory badge for KCSCLE1, now "implemented pending review"; the
  PE-comments geometry check, where a/c = 2 is now within the limits and a/c = 2.5 is the refused case). The four saved-study fixtures
  under `docs/fixtures/` were regenerated because the applicability text, and so the study hash, changed; their cases and summary are
  otherwise identical.
- The existing suites: the cylinder-table tests updated to the new domain; pressure, crack-front, heavy-wall, growth, remaining-life
  and circumferential tests unchanged and passing. Negative control on a clean archive of 0.99.59: the browser test fails at the limits note
  (a/c = 1.5 marked outside 0.03125 ≤ a/c ≤ 1.0) and the Python module cannot import the new engine functions; the two cylinder-table
  tests that asserted the old refusals were rewritten to the printed domain.

## Versions

Application 0.99.60; engine 0.68.1; templates 1.1.0; finder 1.0.1; inventory 2.0.56 (0 partial, 1,602 implemented pending review, 50
reference only). No schema change (14). **No deployment kit:** Codex's review of 0.99.59 ([CODEX_REVIEW_09959.md](CODEX_REVIEW_09959.md))
holds that release for repair (R-85, R-86 on the stale-page notice), and 0.99.60 carries the same notice; the repair follows as 0.99.61.
0.99.56 remains live.
