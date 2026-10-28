# 0.99.50 — Repair from Codex's independent review of 0.99.49 (EDR-H93)

[Codex's review](CODEX_REVIEW_09949.md) of `38f336b` verified the flaw-dimension layout, the loading guidance and the finder repair, and
reported five findings, R-72–R-76, plus a smaller preview gap. This increment repairs all of them. Its Python tests fail on 0.99.49
(49 failures, 25 errors). This is the author's own implementation verification, not independent review ([CODEX_REVIEW_REQUEST_09950.md](CODEX_REVIEW_REQUEST_09950.md)).
Engine 0.68.1 unchanged; inventory 2.0.46 (versions only).

## R-72 (P1): Master Curve read a half-length the route does not take; the preview crashed when it was blank

**Checked.** Confirmed, and older than 0.99.49: the Master Curve crack-front length was `2·c` unconditionally. On the 23 routes whose
crack has no half-length (360°, infinite length, nozzle corner, bars and bolts, rings, the matching weight-function families) the run
used the neutral stand-in for c, so the stand-in decided Kmat (sample-35: 79.84 vs 72.18 ksi√in between the two stand-in sets), a
supplied c changed Kmat although relevance said it was unused, and the new preview raised a TypeError (HTTP 500).

**Rule (`backend/ffs/master_curve.py: crack_front_length`, EDR-H93).** The crack-front length L of Eq. 9F.83 (and 9H.15) comes from
the geometry of the route, never from a half-length the route does not take:

| Crack | L before the 9F.83 cap (100 mm / 4 in) |
|---|---|
| Finite (semi-elliptical) | 2c, as before |
| 360° (circumferential, sphere, the weight-function 360° families) | the circumference at the crack front, 2π(Ri + a) inside or 2π(Ri + t − a) outside |
| 360° at a ring | the circumference at the mean radius |
| Infinite length (cylinder, plate, embedded, weight-function infinite families) | the cap |
| Quarter-circular nozzle corner crack of radius a | the arc πa/2 |
| Bar, straight front | the chord 2√(a(D − a)) |
| Bar, semi-circular front | the arc πa |
| Bar 360° or bolt thread root | the circumference 2π(D/2 − a) |

The record states the basis ("360° crack: circumference 2π·r at the crack front, r = …"). A finite crack without its half-length is
refused with the input named. Annex 9H's L follows the same function (its eligible routes are finite, so 2c). Relevance is unchanged: c
stays unused on those routes, and now a c supplied there, or either stand-in set, leaves Kmat identical. The lengths are the geometry of
the idealised cracks the solutions assume; whether the Master Curve length-size adjustment should be applied this way to 360° and
infinite crack fronts (it reaches the cap in every real vessel) is put to the PE in the EDR.

## R-73 (P1): an explicitly entered ambient yield was overwritten by the Assessment yield

**Checked.** Confirmed: 0.99.49 inferred the link from numerical equality. Now the link is a recorded choice (`state.yieldLinked`): set
when σmsys is prefilled, cleared by any entry in the field (the same number included), by loading a saved assessment and by starting a
new one. The Assessment yield follows into σmsys only while linked, and the note says which it is ("Prefilled … and following it" or
"Entered …"). Codex's probe (38000 entered, Assessment changed to 30400) keeps 38000.

## R-74 (P2): the Annex 9H preview disagreed with the run

**Checked.** Confirmed: the preview set the stress profiles aside, and Annex 9H reads them. The preview now has two paths. A method
that reads no stress (every method but Master Curve with the 9H correction) is previewed with the profiles set aside, as before, which
is the run's value. Master Curve with the 9H correction is first resolved without the correction (to report a genuine toughness error),
then previewed from the request as entered, with nothing stood in for the stresses or the geometry; until those are complete the number is
withheld and a note says why ("Kmat with the Annex 9H constraint correction is shown once the stresses and geometry it reads are complete:
…"). Codex's `constraint-request.json` and two further residual profiles now preview exactly the run's Kmat (69.217, 77.789, 63.911 ksi√in).

**The smaller gap.** Only what a toughness method cannot read is stood in for the preview: a blank pressure, residual or primary
coefficient, and, for a method that reads no geometry, a blank dimension (in proportions the geometry rules accept; a through-wall crack
keeps no depth). Master Curve keeps the geometry genuine, since L reads it. A blank pressure or depth no longer withholds the indexed-curve
Kmat; the assessment's own completeness check is unchanged.

## R-75 (P2): the standalone tools accepted the same unit mistake

**Checked.** Confirmed. The guard is now one function, `toughness_9f.check_specified_yield`, called by the assessment resolver and by
every tool path that reads σmsys (`/api/toughness-estimation`: ASME XI, Master Curve options A–C, electroslag; `/api/charpy-toughness`:
both exemption paths). Codex's requests now answer 422 with the reason for 36 psi and 200 for 36000 psi.

## R-76 (P2): an unsupported declared weld fell back silently while the note claimed it was followed

**Checked.** Confirmed. The note now states what the form holds: "Weld from the solution guide: …" only when the selected weld is the
declared one; when the route takes no Annex 9D distribution for the declared weld, a warning names the declared weld, the welds the route
does take, and the weld shown, and asks for a deliberate choice, a sourced uniform value or a changed declaration; when the selected weld
differs for any other reason it says so. Codex's probe (embedded plate, repair weld declared) now reads "declares Repair weld, but this
route takes no Annex 9D distribution for it".

## Tests

New `tests/test_review_repair_09950.py` (9 tests): Codex's 23 Master Curve configurations preview and calculate with the recorded length
basis, and the preview equals the run; a half-length on a route that does not take it never changes Kmat; the Master Curve is invariant
to the neutral stand-ins on every worked sample; the length basis follows the geometry (infinite, 360°, ring, nozzle, the three bar
fronts); a finite crack without c is refused; the Annex 9H preview equals the run for Codex's request and two further profiles, and is
withheld with its reason when a stress is blank; blank pressure, depth, radius or half-length do not withhold the indexed-curve Kmat;
Codex's tool requests are refused at 36 psi and accepted at 36000 psi.

`tests/browser/assessment-finder.spec.cjs` (R-46): its Charpy-tool marker value 777 psi is now 37700 psi, since the tool refuses a yield
below 10 ksi (found by the first full browser run, kept as `browser-run-first.log`).

New `tests/browser/repair-09950.spec.cjs` (4 tests): Codex's four desired-behaviour probes repeated from its evidence and passing:
the explicitly entered yield stays independent (and the prefilled one still follows), the 9H preview equals the run, the unsupported
declared weld is reported as unavailable, and Master Curve on a round bar previews with its chord length and runs.

## Versions

Application 0.99.50; engine 0.68.1 (unchanged); templates 1.1.0; finder 1.0.1; inventory 2.0.46 (statuses unchanged). No schema change (14).
