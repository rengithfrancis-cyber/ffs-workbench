# 0.99.75 — Repair of R-89 from Codex's review of 0.99.74: the unit switch and the membrane-and-bending profile

[Codex's reviews](CODEX_REVIEW_09974.md) of 0.99.72 to 0.99.74 found no actionable issue in the single material editor
([CODEX_REVIEW_09972.md](CODEX_REVIEW_09972.md)), verified the Table 9.2 values and interpolation against the rendered standard while
leaving the engineering applicability of EDR-H98 explicitly open for the PE ([CODEX_REVIEW_09973.md](CODEX_REVIEW_09973.md)), and held
0.99.74 for **R-89 (P1)**: a unit switch converted the applied σ0–σ4 but neither the recorded membrane-and-bending basis nor the builder's
staged σm and σb. Codex's completed-run reproduction (SI values entered, units switched to US before building) understated the loading about
145-fold, Lr 0.0041 instead of 0.5997, with the run reporting that the basis matched because basis and coefficients had been misread
together. This increment repairs it. It is the author's own implementation verification, not independent review
([CODEX_REVIEW_REQUEST_09975.md](CODEX_REVIEW_REQUEST_09975.md)). No calculation changed: engine 0.68.1, inventory 2.0.71 (versions only).

## Rule

- **The shared unit transition converts the whole primary-profile state.** `convertAssessmentExtras` now converts, with the FAD, library,
  load-case, tearing, LBB and point-basis quantities of 0.99.37: the recorded basis `primaryProfile.membrane_stress` and `bending_stress`; the
  builder's staged `membrane_stress` and `bending_stress`; the builder's typed points, σ by the stress factor and x by the length factor only
  when the x column is a distance (x/t is a ratio; comment lines and blanks are left alone); and it drops the builder's cached `result`,
  `basisPoints` and `error`, so a profile fitted in the old units cannot be applied. The builder shows "Entries converted to SI units; fit the
  profile again before applying it" until the next Fit. The unit handler passes `state.profileBuilder` through the same call as everything
  else; the provenance text is untouched.
- Codex's three paths: an applied basis switched US to SI reads σm = 137.8951 MPa and σb = 34.47379 MPa and the run reproduces it
  (`matches_inputs` true); entries staged and fitted, then switched, show the converted values, lose the stale Apply and build the converted
  coefficients; SI entries switched to US before building give σ0 = 25,000 and σ1 = −10,000 psi and Lr = 0.5997 on Codex's geometry.
- 0.99.74 is otherwise unchanged; the 0.99.73 engineering applicability question stays with the PE as Codex recorded.

## Tests

`tests/test_property_options.mjs` (one new case): the basis and the builder entries convert both ways, a stale fit is dropped, a distance x
converts while x/t does not, comment lines survive, an untouched builder is unchanged. `tests/browser/repair-09975.spec.cjs` (3): Codex's
reproductions inverted, the third asserting Lr = 0.5996875551 on the run. Both fail on a clean archive of 0.99.74 (`b661b5c`). The 0.99.74
and the unit-switch specs pass unchanged.

## Versions

Application 0.99.75; engine 0.68.1; templates 1.1.0; finder 1.0.1; inventory 2.0.71 (versions only). No schema change (14). No deployment
kit is built for this increment; 0.99.69 to 0.99.75 join the next kit after Codex closes R-89.
