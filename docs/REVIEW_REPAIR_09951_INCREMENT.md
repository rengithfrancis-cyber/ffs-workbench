# 0.99.51 — Repair from Codex's closure review of 0.99.50 (EDR-H94)

[Codex's closure review](CODEX_REVIEW_09950.md) of `4171e24` closed R-74, R-75 and R-76 and reported R-77 and R-78, which kept R-72 and
R-73 partial. This increment repairs both. Its Python tests fail on 0.99.50 (6 failures, 2 errors). This is the author's own implementation
verification, not independent review ([CODEX_REVIEW_REQUEST_09951.md](CODEX_REVIEW_REQUEST_09951.md)). Engine 0.68.1 unchanged;
inventory 2.0.47 (versions only).

## R-77 (P1): the Master Curve length treated a bolt's surface crack as a 360° crack

**Checked.** Confirmed. 0.99.50's `crack_front_length` sent the bolt shape to the 360° formula, so the assumed length shrank to zero
at the permitted depth a/D = 0.5 and the run failed; and its readings for nozzle and bar fronts substituted the crack-front arc for
the 2c of Eq. 9F.83, which the page does not state. Codex's §9B.11.4 / Figure 9B.32 reading is right: the bolt solution covers a
semi-circular or straight-front surface crack at the thread root, without stating which.

**Rule (EDR-H94, superseding the readings of EDR-H93).** Eq. 9F.83, L = min[2c, 100 mm (4 in)], is read literally: 2c is the flaw's
length at the surface it breaks, from the figure of each solution. Where the figure leaves 2c undefined the Master Curve is refused
with the reason, where the method is chosen (the preview and the request check) and at the run.

| Crack | 2c | Standing |
|---|---|---|
| Finite (semi-elliptical) | 2c as entered | literal |
| Infinite length | beyond the cap, so L is the cap | literal |
| 360° in a shell (circumferential, sphere, the weight-function 360° families) | the circumference of the cracked surface: 2π·Ri inside, 2π(Ri + t) outside | pending PE confirmation |
| 360° at a ring | the circumference of the inside surface (an internal ring), outside for an external ring | pending PE confirmation |
| Round bar, straight front (Figure 9B.31) | the surface chord 2√(a(D − a)) | pending PE confirmation |
| Round bar, semi-circular front (Figure 9B.31) | 2a at the surface (0.99.50 read the arc πa) | pending PE confirmation |
| Round bar, 360° (Figure 9B.30) | the circumference πD | pending PE confirmation |
| Bolt (KBSC, Figure 9B.32) | **refused**: the front is not stated; use the round-bar route with the front stated, or a supplied toughness | — |
| Nozzle corner crack | **refused**: a quarter-circular crack meets two surfaces; 2c is not defined for it | — |

Every reading other than the literal two adds a warning to the run ("Master Curve length L (Eq. 9F.83): 2c read as the flaw's surface
length … pending PE confirmation (EDR-H94)") and the record carries the basis. The lengths are finite and non-zero over each route's
own depth range (a/D up to 0.625 for a straight front; the chord is D at a/D = 0.5). Nothing reaches the cap by assumption: the cap is
applied by the KJc equation as before.

## R-78 (P2): a cleared ambient yield was refilled by an Assessment edit and labelled "Entered"

**Checked.** Confirmed: 0.99.50 propagated the Assessment yield when σmsys was blank, whatever the recorded link. The value now follows
only while the link is recorded (`state.yieldLinked`), which any entry in the field, a clear included, removes; a loaded or converted
assessment starts unlinked. Codex's cleared-field probe stays blank; its unit-round-trip probe still keeps 38000.

## Tests

New `tests/test_review_repair_09951.py` (6 tests): Codex's bolt sweep (a/D = 0.10, 0.40, 0.49, 0.50) refused at every depth with the
reason, listed on the Material & stress tab, while the same geometry runs with a supplied toughness; the nozzle corner crack refused;
the straight-bar chord over 9B.11.2.2(b)'s depth range with its warning and basis, the semi-circular 2a and the 360° πD; the 360° shell
and ring readings at the cracked surface; the semi-elliptical and infinite readings literal and unwarned; every other worked sample
previews exactly the run's Kmat. `tests/test_review_repair_09950.py` is updated for the refusals and the new bases.

New `tests/browser/repair-09951.spec.cjs` (3 tests): Codex's two closure probes (the cleared field stays blank; the entered value
survives a unit round trip) and Master Curve on a bolt refused where the method is chosen.

## Versions

Application 0.99.51; engine 0.68.1 (unchanged); templates 1.1.0; finder 1.0.1; inventory 2.0.47 (statuses unchanged). No schema change (14).
