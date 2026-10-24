# PE comments of 24 October 2026 — application 0.99.31

Application **0.99.31**, engine 0.61.0 (unchanged), schema 13, coverage inventory **2.0.28**, flaw figures **2.15.0**. Addresses the
owner-forwarded PE comment deck `Comments.pptx` (24 October 2026; six annotated screenshots, slides 2, 3, 5 and 6; the other slides are
blank). The deck is the owner's file and is not committed. Register row EDR-H70. No calculation, applicability rule, record or stored
report changes; the figure caption of newly rendered reports cites the printed page. Implementation verification by the implementing
author, not independent review.

## Comments and changes

| ID | Comment (slide) | Change | Evidence |
|---|---|---|---|
| **C-1** | Getting started shows each step twice numbered: “1. 1 · New assessment” (2) | The ordered list numbers the steps; the step titles no longer carry “1 · ” to “4 · ” | Browser: `pe-comments-09931.spec.cjs` |
| **C-2** | “Nothing is saved until the first run.” struck out (2) | Sentence removed. It was inaccurate: choosing “+ New project…” creates the project when the assessment starts | Browser: the dialog no longer contains it |
| **C-3** | “Crack should be calculated for both 0 degree and 90 degree – for a and c locations”; “flag these warnings when running assessment and values are entered beyond these parameters” (3, with the 9B.5.14.2(d)–(f) limits) | Both points were already calculated (`points`: base φ = 90°, edge φ = 0°; a circumferential crack takes the governing tip of φ = 0 and π by K(φ) = K(π − φ)). For a semi-elliptical cylinder surface crack (KCSCLE1/KCSCLE2, KCSCCE1/KCSCCE2) the results and FAD legend now name them **Deepest point (a)** and **Surface point (c)**. Under the geometry inputs a **Solution limits** line shows a/t, a/c and t/Ri against the implemented 9B.5.10.2(d) / 9B.5.14.2(d) limits as they are typed and turns to a warning naming each limit exceeded; the server still refuses the run. It states that the code’s tables reach a/c = 2.0 while the workbench implements a/c ≤ 1.0 and does not offer the long-crack interpolation below 0.03125 in the assessment | Browser: within limits, a/c = 2 and a/t = 0.88 flagged, cleared on correction |
| **C-4** | Weld joint list: “only long and circ seam weld joint should be available”; “What if the weld is at an angle?” (5) | The start dialog offers the joints of the declared component: cylinder, sphere, ring-stiffened cylinder and elbow — no weld, longitudinal seam, circumferential girth; nozzle — corner joint, piping branch; fillet-weld tee — tee; bar and bolt — none; plate and plate with a hole — seam, girth, repair. A joint already recorded (template, saved declaration) stays listed so the dialog never shows a value other than the one it sends; changing the component resets an unavailable joint to “No weld”. The server still accepts every joint. A note under a seam or girth answers the angle question: the flaw length is taken as measured (9.3.6.2 Option 1) or projected onto the principal-stress plane (Option 2, Eqs. 9.1–9.4) in characterization; Annex 9D gives seam (9D.6) and girth (9D.5) distributions only, so the one used for an inclined weld is an engineering decision recorded with its basis | Browser: option lists for cylinder and nozzle, reset on component change, note shown |
| **C-5** | “Failed to fetch – meaning?”; “There is no solution for this when bending moment loading is selected” (5) | “Failed to fetch” is the browser’s message when no response arrives (network interruption, server restart, ended sign-in session); the declaration in the screenshot returns the 9B.14 arbitrary-stress route when the server answers. Requests that get no response, or an unreadable one, now say so in the workbench’s words. For a longitudinal crack under force and moment the guide returns `loading_reason`: net-section force and moment stress the shell axially, parallel to the crack, so Annex 9B has no longitudinal-crack solution; declare pressure or the through-wall hoop stress | `test_pe_comments_09931.py`; browser: aborted guide request shows the new message; force and moment shows the reason |
| **C-6** | “PDF 759” underlined in the flaw-figure caption (6) | The caption and the CODE FIGURE label cite the printed page (“Figure 9B.15 · page 9B-235”), not the page of the supplied PDF file. Flaw figures 2.15.0 | `test_pe_comments_09931.py`; browser `figures-report.spec.cjs` |

## Not done

- **PDF page numbers elsewhere.** Traces, tables, applicability sources and reports still cite pages of the supplied PDF (“PDF 550”)
  in many places. C-6 was applied to the figure only; replacing every PDF page with the printed page is a wider change awaiting the
  owner’s decision.
- **a/c up to 2.0 and long cracks in the assessment.** The code allows 0.03125 ≤ a/c ≤ 2.0 with the note (e) long-crack
  interpolation; the assessment implements a/c ≤ 1.0 (the calculator tools already go further). Extending the assessment is an
  engineering increment, not a display change.
- **Inclined welds.** No inclined-weld residual stress distribution is offered or implied; the choice stays with the engineer.
