# Codex review fixes R-09–R-18 — application 0.99.2

Application **0.99.2**, engine 0.44.0, schema **13**, coverage inventory 2.0.1. Fixes for every finding of
[CODEX_REVIEW_0982_0991.md](CODEX_REVIEW_0982_0991.md) (review of 0.98.2–0.99.1). Implementation verification by the implementing author;
independent closure against the resulting commit is requested in [CODEX_REVIEW_REQUEST_0992.md](CODEX_REVIEW_REQUEST_0992.md).

| Finding | Fix | Regression |
|---|---|---|
| R-09 High — 1 < Ri/t < 2 endpoint | The upper endpoint is the complete RCSCCL1 reference stress for a cylinder with Ri = 2t at the entered t, a and p (`_rcsccl1_reference`), not the entered geometry with U clamped; the superseded value is reported beside it (EDR-C130; EDR-C117 marked superseded). Saved 360° pressure cases at 1 < Ri/t < 2 from 0.98.8–0.99.1 must be re-run. | `test_cylinders2_coverage.py` (independent endpoint anchors 215.5429 / 220.6616, both surfaces); `test_review_fixes_0992.py::EnvelopeTests` (Codex's probe: Lr 1.119, outside_envelope) |
| R-10 Medium — R_E placement | Eqs. 9F.137 and 9F.142 evaluated as printed, C·(R_E·ΔK)^n and C·((R_E·ΔK)^n − ΔK_th^n) (EDR-C131); laws calculator 1.0.1. | `test_annex9f3_coverage.py` anchors 4.97664e-6 and 4.97454048e-6 |
| R-11 Medium — SI yield default | No default yield strength; the 9F.4.5 shifts refuse a request without it (422). | `test_review_fixes_0992.py::YieldDefaultTests` (Codex's 127.635553 MPa√m case) |
| R-12 Medium — review snapshot | One snapshot for eligibility, binding and rendering; the store refuses the commit when the review, comments, policy or issuances moved. | `IssuanceFixTests.test_r12…` |
| R-13 Medium — supersession and sequence | Only the current package can be superseded; unique sequence index (schema 13) and a verified current predecessor at commit. | `test_r13…` |
| R-14 Medium — provenance | Archived provenance of the record bound separately from the renderer's; both printed. | `test_r14…` |
| R-15 Low — no-PDF identity | PDF note kept out of the package bytes. | `test_r15_r16…` |
| R-16 Low — tool/study clock | Qualification time frozen to the issuance for every package renderer. | `test_r15_r16…` |
| R-17 Low — saved-run claim | The saved-run report names the issued package and its comparison instead of claiming identity for its own format. | `test_r17…` |
| R-18 Low — author backstop | The R-06 guard applies to issuance. | `test_r18…` |

Also: Codex's "123 annex items remain partial" is correct and compatible with the record — the 0.98.18 claim is "no `not_implemented` or
`mapping_pending` item", and the validation records list every partial item per package. The Table 9F.2 ksi/MPa dJ/da inconsistency Codex
noted (508.8 ksi vs 292 MPa) is a supplied-source question for the PEs; both columns stay as printed.

## Verification

Manifest `docs/evidence/reviewfixes-0992.json`: Python on SQLite and local PostgreSQL (including the schema 12 → 13 migration), JavaScript
units, API contracts and the full browser suite.
