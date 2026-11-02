# 0.99.71 — Second repair of R-87 from Codex's review of 0.99.70

[Codex's review](CODEX_REVIEW_09970.md) of `381e13a` closed R-88 (the SI cap display) and the Reference-example preview gap (F2-3d: all nine
Reference examples show numeric previews and material checks, the edited case's preview matches its run) and kept R-87 open on two paths of
the Learn panel's "Fill these values for me": the sample fill wrote the Assessment yield directly, so a linked Annex 9D yield stayed at the old
value while its display still said "the Assessment yield strength" and a draft save kept the mismatch; and a sample profile that replaced the
current one inherited the previous object's link flag, so the sample's own 38,000 psi read as "the Assessment yield strength" and followed the
next typed edit. This increment repairs both. It is the author's own implementation verification, not independent review
([CODEX_REVIEW_REQUEST_09971.md](CODEX_REVIEW_REQUEST_09971.md)). No calculation changed: engine 0.68.1, inventory 2.0.67 (versions only). No
engineering assumption is added. The single material editor Codex recommends remains the owner's decision (action plan, question 5).

## Rule

- **A sample step is one ordered transition.** In `fillSampleStep`, a replaced material or profile carries the sample's own values, so its
  link to the Assessment yield is reset when it is replaced (never inherited from the object it replaces; the revealed-override state for that
  field is cleared too). After the replacements, a filled Assessment yield passes through `assessmentYieldChanged`, the same transition as a
  typed or library value: linked consumers follow it, entered ones stay. A later replacement therefore cannot undo the propagation, and a
  propagation cannot reach a consumer the sample just supplied.
- The 0.99.70 transition, the 0.99.69 link flags and displays, and the 0.99.49 to 0.99.51 contracts are otherwise unchanged. Equality is still
  never inferred.

## Tests

New `tests/browser/repair-09971.spec.cjs` (2), Codex's reproductions inverted on the Learn samples: (A) sample-01, Assessment yield typed to
30,000 psi, Annex 9D chosen (linked, 30,000), the Material step filled: the 9D yield follows to 38,000 and the saved draft carries 38,000 in
both places; (B) sample-06, Assessment yield 30,000 with the 9D yield relinked, the Weld residual step filled: the sample's 38,000 is shown as
an input with "Use the Assessment yield strength (30,000 psi)", not as the Assessment value, and a typed 41,000 leaves it at 38,000. Both fail
on a clean archive of 0.99.70 (`ec8a138`). The 0.99.70 and 0.99.69 specs, the samples sweep and the own-workflow spec pass unchanged.

## Versions

Application 0.99.71; engine 0.68.1 (unchanged); templates 1.1.0; finder 1.0.1; inventory 2.0.67 (statuses unchanged). No schema change (14).
No deployment kit is built for this increment: the 0.99.68 kit is with Codex for pre-deploy checks; 0.99.69 to 0.99.71 join the next kit after
Codex's review.
