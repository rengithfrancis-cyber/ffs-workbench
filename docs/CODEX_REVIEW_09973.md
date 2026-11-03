# Independent review — 0.99.73

Reviewed 2 November 2026 against `0ef53eb` (browser checks), with the unchanged Table 9.2 implementation also exercised in the `1a09bd5` archive. No application file was edited.

**No new software finding in the Table 9.2 lookup. Engineering applicability under EDR-H98 remains explicitly open.** Successfully rendering the source removes the rendering uncertainty; it does not establish that the Level 1 temperatures are the prescribed indexed-curve basis.

## Source reading

I rendered the supplied `API 579-ASME-FFS-1_2021.pdf` with native PDFKit and visually inspected physical PDF pages 485, 486, 877 and 882 (printed 9-31, 9-32, 9F-7 and 9F-12). Source SHA-256 is recorded in the evidence summary. Its committee-copy/publication-status limitation remains unchanged.

- Tables 9.2 and 9.2M identify their values as Level 1 assessment reference temperatures and point to 9F.2.4.4.
- Page 877 visibly distinguishes Eq. 9F.29 (C/2) from Eqs. 9F.30–33 (C/4). The latter incorporate the stated slope safety margin. The approximately 16°F difference at 36 ksi is not a transcription or rendering error.
- There is a real cross-reference tension: 9F.2.4.3 also refers to Table 9.2, while the indexed lower-bound procedure in 9F.4.2.2, Step 3, explicitly directs the reader to 9F.2.4.3. I do not resolve this by declaring the two bases interchangeable. Retain the recorded owner decision and PE applicability review; do not describe the Table choice as engineering qualification of the indexed calculation.

## Verification and request answers

The two author browser tests passed on the isolated 0.99.73 archive. The six Table tests and four membrane tests passed together on 0.99.74. An additional source-derived probe compared **296 printed temperature values**, **280 interval midpoints**, and **32 just-outside-range refusals** with the lookup; all passed. Expected values came from the supplied PDF text extraction, with the tables visually checked, rather than from a second call to the calculator's own data.

Printed row and endpoint behavior is consistent. An internal exact row represented by the interval ending at that row with weight 1 is valid. US and SI use their respective printed datasets; the domains and rounded values are not perfectly interchangeable at a unit conversion boundary. A converted value outside the other printed table should remain a clear refusal, not an extrapolation.

The report branches on `tref_derivation.basis` and retains the prior Charpy derivation branch. No new shape-dependent fault was found in the consumers inspected. Supplied Tref remains the default, preserving stored records. Offering Table 9.2 as the first derived option is enough to expose the owner's choice; it should not silently migrate saved records or be presented as automatically preferable to heat-specific data.

Test-quality note: `test_table_9_2_tref_09973.py:37` ends its warning assertion with `or True`, so that assertion cannot fail. Replace it with a check on the actual calculation limitations/warnings. The implementation contains the warning; this is a non-blocking coverage weakness, not evidence that the warning is missing.

No engineering acceptance, complete downstream study/template sweep, full-suite rerun, kit certification or deployment is claimed. EDR-H97's older source/pairing review is not closed by this narrower Table 9.2 check.

Evidence: [source-derived probes and execution summary](evidence/codex-review-09972-09974-20261102/).
