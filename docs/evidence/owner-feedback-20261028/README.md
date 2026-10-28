# Owner feedback — FFS_Feedback.docx (28 October 2026)

`FFS_Feedback.docx` is the owner's feedback document, copied unchanged. The figures are its embedded images in document order
(`figure-1.png` … `figure-8.png`). The text below is extracted from it verbatim; the figure numbers in parentheses are the document's.

> **Multiple location same input being asked for:**
> - Material properties: It requires input in the fracture toughness 9F and material inputs. Consolidate at one place, see Figure 1 and Figure 2
> - Flaw size: It also requires input at two location seems like one in Assessment inputs and other in Flaw characterization 9.3.6/ Consolidate and keep one, see Figure 3 and Figure 4.
>
> **Fracture toughness Annex 9F section:**
> - I selected Indexed ferritic-material curve, filled all the information needed but not able to run gives error. One the input are given Kmat should be auto calculated and shown.
>
> **Loading option:** This needs to be looked at, I see the option in the drop down but it says not offered.
>
> **Residual stress:** Uniform works, Annex 9D option does not seem to work gives as expected, it gives multiple other inputs to file which I have no clue why. This should also be very similar to the initial selection of flaw.

| Figure | Shows |
|---|---|
| 1 | Assessment tab, section 3 "Material inputs": designation A36, yield strength 36000 psi, temperature 0 °F; "Toughness is calculated from the indexed curve in Material & stress." |
| 2 | Material & stress, Annex 9F indexed ferritic-material curve: KIC, no hydrogen, Tref from the ASME exemption curve and Charpy energy (9F.29), Curve A, **σmsys entered as 36 in the psi field**, carbon steel, Charpy and cap blank, both evidence text boxes blank |
| 3 | Assessment inputs (Ri 162, t 0.5, a 0.0625, c 0.0625 in; pressure 5000 psi) beside Flaw characterization 9.3.6 (measured 2cm, length method, depth method, measured am, all blank) |
| 4 | The same for a flat plate (t 0.5, a 0.0625, c 0.125 in) with the flaw-geometry figure |
| 5 | Solution guide: cylinder, surface, longitudinal, finite, inside, loading "Membrane and bending", no weld → "LOADING NOT OFFERED" on the semi-elliptical route |
| 6 | Residual stress, Annex 9D: longitudinal seam, cylinder, perpendicular, as-welded, specified minimum + 10 ksi, base yield 36000 psi, inside surface, weld width and distance blank, two evidence boxes |
| 7 | Workspace header: "Applicability check not satisfied. Resolve the blocking checks before calculating." on Test2 (KCSCLE1), journey step 5 Weld residual stress |
| 8 | Applicability: NOT SATISFIED 1 — "Material/profile numerical prerequisites: Nonuniform secondary/residual profiles require KCSCLE2 or full Eq. 9B.187 with A0 and A1."; 22 require review |

Repaired in 0.99.49 ([OWNER_FEEDBACK_09949_INCREMENT.md](../../OWNER_FEEDBACK_09949_INCREMENT.md)).
