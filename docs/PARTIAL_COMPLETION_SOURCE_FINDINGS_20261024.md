# Source findings for the partial-completion plan

24 October 2026. Read with [Claude's implementation plan](CLAUDE_PARTIAL_COMPLETION_PLAN.md). These findings distinguish issued corrections, observations from the supplied PDFs, and numerical hypotheses. They are research evidence, not engineering acceptance or a completed independent review of the application.

## Sources obtained and checked

| Source | Identity and location | Use and limitation |
|---|---|---|
| Supplied API 579-1 / ASME FFS-1:2021 | Repository root, `API 579-ASME-FFS-1_2021.pdf`; 1,478 pages | Governing transcription source. Committee-use marking remains; publication status is unverified. |
| Supplied API 579-2 / ASME PTB-14:2023 | Repository root, `API_579-2_ASME_PTB-14_2023.pdf` | Examples 9.5 and 9.7. This copy also carries committee-use markings; it is corroborating evidence, not an issued correction to the 2021 equations. |
| Official ASME 2021-edition errata, record 23-879 | [Committee errata listing](https://cstools.asme.org/csconnect/CommitteePages.cfm?Committee=N10000030&CommitteeErrata=yes), row posted 20 July 2023; [observed PDF download](https://cstools.asme.org/csconnect/Filedownload.cfm?thisfile=R023879.pdf&dir=&46319.5748611) | Downloaded and inspected. PDF title: *Errata 1*, D.A. Osage, 19 July 2023, version 4; 108 pages. Local copy: `.work/partial-scope-20261024/R023879.pdf`. |

SHA-256 values:

```text
2021 base: 1935bc585d0e1987a73e60b54d98e26b9c1a53c28dd43de99ff5ce16f8545a66
2023 PTB:  4fc450d2214038a00f3bffd9477a77598911cbb87d48df60e6d100676fed9d63
Errata:    c157363b903ac77e78ae6e276aa2ec5fa54c96dac0c038d265eaa425964ee873
```

The official listing was inspected through the browser; the PDF was downloaded from that listing. The download wait timed out, but the complete 11,661,161-byte file was present and opened successfully. The local PDF, extraction and renders are research materials under `.work`, not public web assets. If working in another checkout, acquire the PDF from the listing and verify its hash. Do not assume ignored research files will be present after a Git clone.

This establishes the identity of the acquired 2023 errata. It does not establish that no later correction exists, that the base PDF matches every issued page, or that all corrections are already implemented. The [API addenda/errata guidance](https://www.api.org/products-and-services/standards/addenda-and-errata) and [ASME committee contact guidance](https://www.asme.org/codes-standards/asme-code-committee/contact-committees) provide further official acquisition/inquiry paths.

Source inspection used existing page-labelled extracts and native PDFKit page renders. Critical signs and coefficients were checked visually rather than trusting text extraction of redlines. The evidence index names the checked pages. No source PDF was modified.

## Official errata triage

The errata summary on PDF pages 1–3 lists 29 items. The following table assigns all of them a disposition for this work; an audit task is not a claim that the current implementation has been fully checked.

| Items | Corrected source / errata PDF pages | Finding or required audit |
|---|---|---|
| 1–4 | Annexes 2D/2E; pages 4–7 | Construction-code name, Eq. 2E.45 symbol and material table labels. Audit any Part 9 dependency that transcribes these. Full Annex 2D/2E implementation is not implied. |
| 5–6 | Part 7; pages 8–9 | Outside the present Part 9 implementation scope; retain the correction reference if a shared Part 7 dependency is later introduced. |
| 7 | Eq. 9B.56, printed 9B-10; page 10 | Confirmed baseline mismatch: B2 cubic coefficient `5.52318` becomes `5.3462`. |
| 8 | Eq. 9B.69, printed 9B-11; page 11 | Confirmed baseline mismatch: gamma's quadratic term changes from negative to positive `0.484875*(a/t)^2`. |
| 9 | Annex 9B reference [6], printed 9B-50; page 12 | Update applicable bibliography/provenance. This is not reference [34], which underlies the disputed interior-front equations. |
| 10–11 | Printed 9B-126 and 9B-150; pages 13–14 | Corrected t/Ri and a/c table-axis labels. Inspect the replacement pages against dataset axes, interpolation and raw-label annotations; do not alter numerical table cells without evidence. |
| 12–13 | Printed 9B-237 and 9B-242; replacement figures among pages 15–18 | Correct crack-depth dimension a. Compare with current figure assets and the in-flight 0.99.31 figure work before editing. |
| 14–15 | Tables 9C.1 / 9C.3, printed 9C-33 / 9C-39; pages 19–20 | Column heading is a/t rather than a/c. Confirm the existing code uses the corrected ratio, then update the interpretation provenance, including EDR-A04 and the circumferential equivalent. |
| 16 | Eqs. 9F.3/9F.4, printed 9F-4; page 21 | Confirmed baseline mismatch: both temperature-shift expressions need a leading minus sign. Eq. 9F.1 energy scaling is not corrected here. |
| 17 | 9F.4.2.1(e), printed 9F-12; page 22 | Replace the duplicated upper-shelf prescription with a reference to 9F.4.4.2(b). Use the replacement paragraph: the summary's wording contains inconsistent intermediate references. Audit the old X-bar ≤ 12 / J ≤ 120 versus referenced ≤ 15 / ≤ 150 qualification and EDR-C127. The cap numbers are not themselves shown to be wrong. |
| 18 | 9F.4.3.2(b)(5), printed 9F-16; page 23 | The beta criterion uses Charpy energy 28 J / 20 ft-lb, not a temperature. Baseline `master_curve.py` already applies the energy comparison. Update EDR-A06 and its source basis, retaining regression evidence. |
| 19 | 9F.4.7.3(a)(1)(ii), printed 9F-24; page 24 | Confirmed baseline mismatch: post-1990 default J changes from 50 to 100. |
| 20 | 9F.5.3.6, printed 9F-35; page 25 | Correct cross-reference to 9F.5.2.3. Audit guidance/source links. |
| 21–22 | 9J.3.2, printed 9J-5; page 26 | Correct the Table 9J.3 reference and specified temperatures to 120°C / 248°F. Keep these with any future Level 2 MAT implementation. |
| 23–29 | Parts 10, 10B, 14, 14B; remaining pages | Outside this plan's engineering scope. Record that disposition; do not silently broaden the increment to creep/fatigue methods. |

The acquired errata lists **no correction to 9.4.3.1, 9B.288, or 9B.291**. It therefore does not directly close either main source blocker for the 26 entries.

Confirmed numerical comparisons above are against frozen implementation `57f9b86ae419eb19a9697310229fad6ef144821c`, not a claim about a later Claude revision. The code locations are `weight_function.py::plate_closed_form_coefficients`, `toughness_9f.py::subsize_charpy`, and `t0_shifts.py::J_VINTAGE`. Source item 17 needs a caller and qualification audit; it is not included in the four proven numerical mismatches.

### Subsize Charpy check

The probe extracts only `subsize_charpy` from the frozen file. For CVss = 30 ft-lb, tss = 0.125 in and TTss = 0°F:

| Quantity | Frozen implementation | With official temperature-sign correction |
|---|---:|---:|
| Temperature shift / resulting TTstd | −63.89073039147623°F | +63.89073039147623°F |
| Converted full-size energy | 94.48818897637796 ft-lb | Unchanged |

EDR-D13/D14's temperature-sign uncertainty can now cite an issued correction. The owner's workbook's inverse energy ratio remains a different issue; the errata does not support adopting it. Trace this helper's actual consumers before assigning an assessment impact: the existing record describes a helper that does not automatically feed a calculation.

## Interior-front formula research

The printed 9B.14.4/9B.14.5(c) formulas on base-PDF pages 568–569 were compared with `crack_front_coefficients`, `g2_g4_at_phi`, and the weight-function forms. M2 and the G42 coefficient in the code match the supplied source. An unsupported claim of a transcription fix would therefore be misleading.

For a normalized crack depth a = 1, define a degree-n moment by integrating `(x/a)^n*h(x,phi)` across both pieces and dividing by `sqrt(pi/Q)`. Uniform and linear reference loading require the first two moments to recover G0 and G1. The supplied research uses two independent integration paths:

- exact expansion and power integration after substitutions `u = 1-x/z` below the split and `v = x/z-1` above it;
- 20,000-point midpoint integration after square-root substitutions remove the endpoint singularities.

Neither path calls the application's segment integrator. Frozen M1/M3/M4 and the printed closed-form G2–G4 are extracted separately. This tests consistency of the formulas; it does not independently establish the physical solution from fracture mechanics or finite elements.

The candidate M2 sign reversal restores both reference-load identities. With that reversal, G2 and G3 agree with the exact moments. A remaining G4 discrepancy is removed by the 909 → 910 change in the `eta*z` term of G42. Both changes remain hypotheses pending independent derivation and an appropriate source/engineering decision.

| Executed probe | Result |
|---|---|
| Coefficient grid | 243 combinations: G0 = 0.4, 1.0921, 2; G1/G0 = 0.2, 0.5, 0.8; Q = 1, 1.5189, 3; angles 5°, 10°, 20°, 30°, 45°, 60°, 70°, 80°, 85° |
| Candidate M2 reference identities | Maximum absolute ratio error from 1: `9.592326932761353e-14` |
| Candidate M2 plus G42=910 | Maximum absolute G2–G4 difference from exact moments: `7.763095721813329e-13` |
| Exact versus numerical integration | Six angle/variant groups at 10°, 45°, 80°, degrees 0–4; largest absolute difference `2.2685765488361653e-9` |

The grid includes arbitrary coefficient combinations for algebraic coverage. It is not an all-geometries validation, and excludes endpoint limits and extremely near-endpoint conditioning. Its small errors are evidence of internal consistency, not an engineering tolerance or acceptance limit.

### PTB-14 Example 9.7: a usable independent reference

PDF pages 392–396 (printed 9-36–40) give a circumferential-cylinder example with a = 4 mm, c = 7.5 mm and phi = 45°. The rounded final A0/A1 coefficient rows on PDF 393 yield:

```text
G0 = 1.09211984375
G1 = 0.52019171875
Q  = 1.518906341048969
M1 = -0.3327009003951753       (example rounds to -0.3327)
M3 = -0.7719997117024417       (example rounds to -0.7720)
```

| Check at 45° | As printed | Candidate M2 |
|---|---:|---:|
| Uniform moment / G0 | 0.6492616597095571 | 1.0000000000000004 |
| Linear moment / G1 | 0.8512328426640512 | 1.0000000000000004 |

The printed G2/G3/G4 expressions give approximately 0.3094135375, 0.1992923858 and 0.1339479508. Candidate-M2 integration gives G4 approximately 0.1339448911, agreeing with the 910 variant. Both G4 variants round to the example's **0.1339**: the example cannot adjudicate that coefficient. Do not call it proof of official errata.

PDF 398 / printed 9-42 supplies an additional FAD benchmark at 45°: plane strain, radius `sqrt(c²*cos²(phi) + a²*sin²(phi)) = 6.0104 mm` (rounded), effective length 6.1045 mm, Phi0 = 1.0078, corrected secondary/residual KJ = 10.1877 MPa√m, and X = 0.6933. These are source-reported values checked visually; the current probe does not reproduce the entire FAD example. Complete that benchmark as part of P4 and distinguish its conventions from a universal interior-front rule.

### Missing source and proposed inquiry

Annex 9B reference [34], base PDF 576 / printed 9B-52, is a **1998 private communication from T.L. Anderson to D.A. Osage**. No copy was obtained. References [32] and [33] identify earlier published weight-function work, but are not a verified replacement or correction for [34].

Draft question for an authorized committee/author inquiry; **not sent**:

> For API 579-1/ASME FFS-1:2021, please confirm the issued forms of Eqs. 9B.288 and 9B.291 and whether a correction or interpretation exists beyond errata record 23-879. Using Eqs. 9B.290/292/293 with the printed M2 does not recover the uniform and linear reference loads when Eqs. 9B.298/299 are integrated. Reversing M2 to (3−M1)/3 restores those identities in the attached calculations. The fourth moment then agrees with G42 when its 909 eta z term becomes 910 eta z. Can the derivation or the relevant part of reference [34] be supplied, and can the valid endpoint limits be confirmed?

Attach the small probe script/results and precise equation/page references, not unrestricted copies of licensed source material. A reply must be recorded with its actual authority and scope; a private technical opinion is not automatically an issued code correction.

## Level 2 cross-reference research

Base PDF 457–458 / printed 9-3–4 introduces 9.2.2(a)–(d) and additional Level 1 restrictions in (e). PDF 469 / printed 9-15 contains both 9.4.2.3's use of a Level 2 calculation within Level 1 and 9.4.3.1's own Level 2 cross-reference to 9.2.2(e)(1). The ambiguity is present in the supplied page, not just in the implementation.

PTB-14 Example 9.5, including PDF 370 / printed 9-14, distinguishes the extra Level 1 conditions but satisfies them in the worked case. The Demethanizer work and heavy-wall coefficient domains can motivate inquiry; they cannot themselves amend the source's eligibility requirement. EDR-A02 should distinguish that inference from an issued interpretation.

Draft question; **not sent**:

> Does 2021 paragraph 9.4.3.1 intentionally require every condition in 9.2.2(e)(1) for a Level 2 assessment, or should it refer to the general 9.2.2 conditions together with the selected solution's domain? Please identify an applicable interpretation or correction and clarify the treatment of thick-wall components, large flaws and structural discontinuities, including when a Level 3 assessment is required. Please also distinguish this from 9.4.2.3's use of Level 2 calculations within Level 1.

Additional information still needed: a verified issued base edition; any subsequent applicable corrections; the source/engineering disposition for the two formula hypotheses; the Level 2 interpretation; the interior-front constraint and length policy by route; and qualification of the selected table interpolation/domain choices. These do not prevent the confirmed errata work or preparation of independent tests.

## Reproduce and preserve

From the repository root, run:

```bash
python3 -B docs/evidence/partial-closure-20261024-probes.py
```

The script uses `git show` at the frozen revision, extracts only selected pure functions, imports no application, and opens no database. It prints JSON containing all 26 exact partial rows, deduplicated explicit limitations in other inventory rows, source-code hashes, candidate comparisons and assertions. The saved output is [the JSON beside the script](evidence/partial-closure-20261024-probes.json); preserve it rather than overwriting it with results from a different baseline. No full Python, JavaScript, browser or end-to-end application suite was run for this planning task.
