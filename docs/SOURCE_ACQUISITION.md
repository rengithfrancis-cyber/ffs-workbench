# Governing source acquisition

**Update, 15 October 2026:** the owner supplied `API 579-ASME-FFS-1_2021.pdf`, 1,478 pages. Acquisition is complete for this local copy; publication status is unverified because of its committee-use footer, and the owner confirmed the status is unknown. See [the source registration and implementation](GOVERNING_SOURCE_INCREMENT.md). Tables 9B.12/13 and 9.3 are present. Table 9.3 and automatic Tables 9B.12/13 are now connected; the coefficient workbook is no longer required to extract the 9B data. See the [0.14.0 coefficient increment](CYLINDER_TABLES_INCREMENT.md). Applicable corrections and independent source/procedure review remain open.

Historical search date: 14 October 2026. Selected edition remains **API 579-1 / ASME FFS-1:2021**.

## Verified routes

| Source | Finding | Project use |
|---|---|---|
| [ASME FFS-1 product page](https://www.asme.org/codes-standards/find-codes-standards/fitness-for-service) | Lists FFS-1:2021 and a PDF product option, order number A1642Q. | Obtain the governing standard through an existing entitlement or purchase. The public product description is not the full standard. |
| [API purchasing and subscriptions](https://www.api.org/products-and-services/standards/purchase) | Links the API Webstore, organizational subscriptions and authorized distributors. | Alternative source, including any existing company subscription. |
| [API 2025 publications catalog](https://www.api.org/-/media/files/publications/2025-catalog/2025_pubs%20catalog.pdf) | Lists API 579-1/ASME FFS-1 as fourth edition, December 2021, product C57904, 1,478 pages. Also identifies the 664-page PTB-14:2023 example manual as illustrating the December 2021 assessment procedures. | Confirms the distinction between the missing standard and the supplied example manual. API's publication date for the example manual differs from the ASME edition designation; retain the actual supplied document's identity and hash. |
| [Official 2021 table of contents](https://www.asme.org/getmedia/5726e673-eb65-456e-913d-3d0dce0359ff/asme-ffs-1_2021_toc.pdf) | Public contents for the selected edition. | Scope inventory only; it does not contain the required numerical tables. |

ASME's product page directs previous purchasers to the Digital Downloads area of their account. No account was accessed, purchase made or subscription started in this session. Prices are omitted because product selection, currency and terms should be checked at acquisition.

## Search outcome and remaining gaps

No verified, freely downloadable full 2021 standard was located. No verified copy of the exact **TB9.12** workbook shown in Sample.pptx was located. Searches included its exact identifier and combinations of Table 9B.12, API 579, Excel, coefficient workbook and companion downloads. This is a search outcome, not a claim that the workbook does not exist. The official catalog and product pages did not establish it as a supplied companion file.

The workbook would help cross-check interpolation, but it is **not mandatory** if the complete, reviewed 2021 coefficient tables and interpolation instructions are available. We can implement interpolation directly from those tables. The supplied tables are now transcribed and versioned, with explicit interpolation/source caveats; independent qualification remains pending.

A current, complete errata/addenda inventory has not been verified. Record the actual source revision and applicable corrections when the standard is acquired. Do not silently switch to a different edition.

## Next engineering work after acquisition

1. Register the standard's source hash and edition; identify any corrections used.
2. Map main Part 9 applicability, interaction Table 9.3, Annex 9B coefficient data and the matching 9C reference-stress branch.
3. Transcribe the necessary table domain and coefficients into a versioned dataset with page/table provenance and independent checking.
4. Test every axis boundary, grid node, interpolation corner and out-of-domain refusal before enabling general geometry.
5. Complete Example 9.5 through the full FAD procedure, then address the Demethanizer suite and broader Annex 9A–9F scope.

Project editing, revisions, saved-run comparisons and report generation can proceed independently. The current engine retains `partial` / `not_evaluated` status.


## Interim implementation authorized by owner

Application 0.3.0 allows manual A0/A1 input bound to geometry ratios and manual Table 9.3 ξ bound to calculated Lr/X. This removes the need to wait for the workbook when an analyst can supply reviewed coefficient values for the supported branch. General interpolation, method domains and wider Annex 9A–9F coverage still require the governing source. The selected numerical FAD chain is now implemented from the supplied worked examples; overall equipment acceptance remains unevaluated.
