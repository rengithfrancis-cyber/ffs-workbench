# 0.99.70 — Repairs from Codex's review of 0.99.69 (R-87, R-88) and the Reference-example preview (F2-3d)

[Codex's review](CODEX_REVIEW_09969.md) of `502d092` found two issues in the 0.99.69 derived material fields and recommended going on to the
single material editor. This increment repairs the two findings and closes the Reference-example preview gap Codex reported in its
reproduction ([CODEX_FEEDBACK_2_REPRODUCTION.txt](CODEX_FEEDBACK_2_REPRODUCTION.txt), plan item F2-3d). It is the author's own implementation
verification, not independent review ([CODEX_REVIEW_REQUEST_09970.md](CODEX_REVIEW_REQUEST_09970.md)). No calculation changed: engine 0.68.1,
inventory 2.0.66 (versions only). No engineering assumption is added. The single material editor remains the owner's decision (plan question 5).

## R-87 (P2) — a library material left the linked yields stale, labelled "Entered", with the link still live

**Checked.** The library-apply handler set the Assessment yield directly; the two consumers that followed it (the prefilled σmsys, the
Annex 9D base yield) kept the old value, their derived display disappeared because it required equality as well as the flag, the σmsys note
said "Entered" although nothing had been entered, no relink button appeared because that read the flag alone, and the next typed Assessment
edit overwrote both because the flags were still set. Codex's probe: Example 9.5 at 38,000 psi, a 45,000 psi library material applied, both
consumers stayed at 38,000 and were consumed by the run, then a typed 46,000 moved both.

**Repair.** Every change of the Assessment yield strength passes through one transition, `assessmentYieldChanged`: a linked consumer follows
it, an entered one stays. The typed input and the library application both call it. The displays and the note read the link flags alone
(the transition keeps linked values equal; equality is never inferred). Loading the source example's property methods resets the links,
because those values are the example's own. After a library application the linked consumers show the library value as derived, with the
override still one click away; entered values are untouched and their "Use the Assessment yield strength (45,000 psi)" button names the
shared value.

## R-88 (P3) — the SI default cap read 110 MPa√m while the engine uses 109.88

**Checked.** The 0.99.69 derived display hardcoded 110 MPa√m; the engine's default is 100 ksi√in converted (109.884 MPa√m). Entering the
displayed 110 changed the result by about 0.1 % and turned the default into a user override.

**Repair.** The display takes the converted value from the same conversion factor the engine applies (`sifFactor`), shown at two decimals:
"Cap 109.88 MPa√m applies (100 ksi√in converted, the value the engine uses)". US customary still reads 100 ksi√in. The engine default,
the override and the reset are unchanged.

## F2-3d — Reference examples get the live toughness preview and the completeness strip

**Checked.** The input check ran only for a new assessment or a general draft; a Reference example (Example 9.5, the Demethanizer cases)
has editable material fields but showed "Kmat appears here once its inputs are entered" even after a successful run, and no "still needed"
strip. Codex also noted that the 0.99.69 test asserting "Kmat" in the preview was satisfied by that placeholder.

**Repair.** The check runs for every editable assessment in the workspace (`refreshInputCheck`, `propertiesCheckHtml`, `invalidate`), and
the first preview is requested when the workspace renders without one, so a Reference example shows the resolved Kmat and Tref before any
run. The examples' recorded values are unchanged. The 0.99.69 preview test now asserts a numeric "Kmat = …" after the evidence texts are
entered.

## Tests

New `tests/browser/repair-09970.spec.cjs` (4): Codex's library probe inverted (linked consumers follow the library value and a later typed
edit; shown as derived throughout); the independent-override control (entered 36,000 and 38,500 psi survive the application and the edit,
and offer the way back with the shared value named); the SI cap text; a Reference example's live preview and strip. The three repair tests
fail on a clean archive of 0.99.69 (`1343b6f`); the independent-override control passes there, as Codex found. The 0.99.69 preview assertion
is strengthened as Codex asked.

## Versions

Application 0.99.70; engine 0.68.1 (unchanged); templates 1.1.0; finder 1.0.1; inventory 2.0.66 (statuses unchanged). No schema change (14).
No deployment kit is built for this increment: the 0.99.68 kit is with Codex for pre-deploy checks; 0.99.69 and 0.99.70 join the next kit
after Codex's review.
