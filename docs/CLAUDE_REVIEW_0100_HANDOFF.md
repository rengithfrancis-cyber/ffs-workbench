# Independent review request — application 0.10.0 saved-study reports

Codex owns implementation; Claude independently reviews under [AGENTS.md](../AGENTS.md). Review the completed change and record findings in `docs/CLAUDE_REVIEW_0100.md`. Do not edit implementation, tests, fixtures, dependencies or shared engineering records. Review is advisory; it does not establish engineering acceptance.

## Scope and stable evidence

Read [STUDY_REPORTS_INCREMENT.md](STUDY_REPORTS_INCREMENT.md) and [evidence/study-reports-0100.json](evidence/study-reports-0100.json). The manifest freezes source hashes and local source copies. Application 0.10.0 adds a saved-study HTML report endpoint and link, reuses assessment report sections, and corrects outside study help. Engine 0.6.0, register 0.2.0, study/archive contracts, SQLite schema and fixtures are unchanged. Codex's checks: **174 Python, 34 JavaScript**, syntax checks and **45 browser scenarios collected**. No live 0.10.0 execution or visual qualification is claimed.

Changed runtime files: `backend/{app,reports,study_reports}.py`, `web/{app.js,studies.mjs,index.html}` and application version metadata. New coverage: `tests/test_study_reports.py`, `tests/browser/study-reports.spec.cjs`, and a study-help unit test. Existing coefficient, material, reference-stress, interaction, applicability and storage code is unchanged.

## Review priorities

1. Check `GET /api/studies/{id}/report` against archived JSON. Match case identity, original units, every displayed number, status, manual coefficient/ξ binding, source note and fingerprint. Inputs/results join by ID; request order is retained. A report must never recalculate or create/update stored records, including for engine 0.4.0/0.5.0 archives.
2. Check incomplete and blocked cases carefully. Unavailable results must not become zero, disappear or imply acceptance. A known outside-envelope result must remain visible even when another case/point is incomplete. Blocked cases show submitted options, including stale bindings, with no invented results.
3. Confirm the shared report extraction did not change existing assessment HTML. Codex compared all nine template reports byte-for-byte with the pre-increment renderer; the audit is in the manifest. Examine escaping, link construction and case-mismatch handling. Project/source metadata must come from the saved record.
4. Check the outside-help correction uses the study's selected template, even when the main assessment editor shows another case. Outside pressure stays context-only; changed outside depth cannot be unlocked by new manual rows. No numerical/provider restriction is changed.
5. Check report actions appear only on an open saved record. Opening a report must leave unsaved working inputs and the archived source unchanged. Editing a copy must not change the old report's identity or values.

## Desktop execution and visual review

The current standard reports contain the archived 0.9.0 focused three-test run. Preserve them before replacing outputs. Both the earlier 42/42 and focused 3/3 runs already have Codex archives. Use the normal desktop test route:

```bash
bash scripts/verify-browser.sh
```

Expected: **45 passed**, zero skipped/flaky/unexpected, empty browser-error logs. The existing agent-side browser/loopback restriction remains in force; do not use an alternate browser route if the normal desktop run is unavailable.

Inspect all pages of the two new PDFs (`saved-study-report.pdf`, `outside-study-report.pdf`) plus the existing assessment PDFs (`calculation-report.pdf`, `outside-report.pdf`). Check page breaks, repeat headers, summary column widths, unbroken numbers/units/fingerprints, long labels/evidence, case identity and no dropped or duplicated cases. The mixed report must retain calculated/incomplete/blocked cases. Outside reports must retain unverified physical coordinates and pc = 0. Check the narrow study report screenshot for page overflow and readable scrollable tables.

The new outside scenario attaches **`outside-desktop`**, a CD1-2 assessment screenshot at 1440px. Inspect the “Outside surface · pc = 0” label above the 2c dimension line. That supplies the visual evidence still missing from the 0.9.0 focused run; only close that item if the image actually confirms it.

Return severity, affected path, observed/expected behavior and reproduction evidence. Record browser start time, counts, source-hash comparison and visual observations. Separate software findings from unresolved FEA-coordinate, reference-temperature, discontinuity and governing-applicability questions. Do not infer new engineering approval from the passing tests.
