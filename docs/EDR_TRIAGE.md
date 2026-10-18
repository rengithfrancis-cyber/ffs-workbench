# Decisions register triage — interpretations and omissions

Postmortem action 2 (2026-10-17): every entry of [ENGINEERING_DECISIONS_REGISTER.md](ENGINEERING_DECISIONS_REGISTER.md) is
classed as one of:

- **Interpretation** — how a clause was read (an equation form, a datum, an interpolation rule). Verified by an engineer,
  not scheduled as work.
- **Enforced limit** — a domain or combination the product *refuses* with a message. Safe by construction; listed in the
  register, not here.
- **Omission** — a requirement ("shall", a required step or load case) that the product does not apply and could apply
  silently. Each one carries a product flag today, a roadmap version, and the owner decision it needs. These are the
  entries that can produce a wrong number without a wrong message, so they are tracked here until closed.
- **Superseded** — an earlier omission closed by a later entry.

Method: keyword screen of the 195 entries (62 candidates), then a read of each candidate. Entries not listed below are
interpretations or enforced limits. Re-run the triage when entries are added.

## Omissions open

| Entry | Clause | What is not applied | Product flag today | Roadmap | Owner decision |
|---|---|---|---|---|---|
| EDR-C35, C80 | 9.5.1.1(g) requires a Level 3 assessment when subcritical growth is possible | Level 3 Methods A, B and D and the 9.4.4.2 record are available since 0.90.0 (EDR-C101, F05); the Annex 9H constraint adjustment since 0.90.1 (EDR-C102); Methods C and E are out of scope; the remaining-life workflow does not yet require a Level 3 record | Remaining-life block prints "Level 3 … not evaluated" unless a Level 3 record is attached; disposition stays not evaluated | — | Whether a policy should require a Level 3 record when remaining life is evaluated |
| EDR-G13, G15 | 9.5.2.2 STEP 1 and the limitations (b)–(e), non-PWHT circumferential welds | Not evaluated | Printed as "not evaluated" in the LBB steps | 0.87.0 / 0.90.0 | Who evaluates STEP 1 for each case |
| EDR-G12 | 9E.1.2.4 residual-stress crack-face rotation in the opening area | Not included | COA report note | 0.89.0 | Whether the omission is conservative for the service |
| EDR-F04 | 9.3.7 sizing uncertainty; 9.3.1.2 sensitivity analysis | Not implemented | Inspection-evidence review flag (0.81.0); no uncertainty treatment | 0.90.0 | Sizing uncertainty policy per inspection method |
| EDR-F02 | 9.3.6.6(b)(2)(ii) recategorization interpolation | Not implemented (the through-wall part of the entry is stale: through-wall solutions exist since 0.2x) | Reported only | 0.89.0 | — |
| EDR-D10 | Part 3, 3.1.5(h) items (a)–(g) and the Level 2 Part 3 methods | Not evaluated | Component block prints the screening as partial | — (Part 3 scope) | Whether Part 3 beyond the Level 1 MAT check is in scope |
| EDR-G07 | 9.5.1.2 STEP 6 conditions (2)–(5) | Not evaluated | Printed as "not evaluated" | — | Who evaluates them per record |
| EDR-D01, D03 | 9.3.5.1, Table 9.2 | T<sub>ref</sub> and yield strength supplied, not derived from the material specification | Toughness-evidence review flag; yield has no flag | 0.86.0 | Materials library content and provenance |

| EDR-D14 | 9F.2.2(b) sub-size Charpy, Eqs. 9F.1–9F.4 | Printed sign of T_shift conflicts with 9F.2.2(a)(2) and the owner workbook | Caution printed on every conversion; converter feeds no calculation | — | **Owner: choose printed, workbook or printed energy with positive shift** |

## Superseded

| Entry | Closed by |
|---|---|
| EDR-C04 (cut-off ≤ 1.0 only) | EDR-C91 (0.78.0): Figure 9.19 note 2 classes and the flow-stress basis |
| EDR-C30, C41, C47, C57, C61, C66, C70 (Annex 9D refused at circumferential, sphere, plate, nozzle, bar, ring and fillet cracks) | EDR-C87–C90 (0.77.0): Annex 9D at every welded joint; bars and bolts have no weld |
| EDR-C67 (uniform residual only at a fillet toe) | EDR-C87 (0.77.0) |
| EDR-C78 (9B.12.2 guide table only) | EDR-C94 (0.80.0): the general-solution route |
| EDR-C90 (heat input as a class only), C92 (no Table 9D.1 look-up) | EDR-C92, C93 (0.78.0, 0.79.0) |
| EDR-E04 (9D.4.2 pressure-test reduction not applied) | EDR-E05 (0.89.0): a user-quantified factor with its basis and a review flag; the owner still decides whether a policy should forbid it |
| EDR-C91 note 3 (redundancy cut-off not applied) | EDR-C100 (0.89.0): an extended cut-off with the collapse analysis and constraint statement recorded and a review flag |
| EDR-G14 (one load case per calculation for LBB) | EDR-C98 (0.87.0): every listed load case carries its own LBB evaluation; which cases are applicable stays a user statement |

## Interpretations that read like omissions (no action)

EDR-B12 (9F.2.4.4 Charpy equations for the Level 1 T<sub>ref</sub>: Table 9.2 is the primary route), EDR-C44 (optional
finite-width forms: omission is conservative per the note), EDR-C33 and G09 (environment-specific growth data: refused,
not silently substituted), EDR-C21 (moment orientation: stated limit), EDR-C87 (crack-face fits refused for the fillet).
