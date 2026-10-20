# Competitive landscape and go-to-market strategy

19 October 2026. Prepared by Claude at the owner's request from public web sources read on that date and from the project's own
records ([ENTERPRISE_SAAS_OBJECTIVES.md](ENTERPRISE_SAAS_OBJECTIVES.md), [CODEX_ENTERPRISE_REVIEW_0960.md](CODEX_ENTERPRISE_REVIEW_0960.md),
[REVIEW_ISSUANCE_DESIGN.md](REVIEW_ISSUANCE_DESIGN.md), [FIRM_ACCESS_DESIGN.md](FIRM_ACCESS_DESIGN.md)). Competitor claims are the
vendors' own and were not tested; no vendor publishes prices, so every price here is a hypothesis to test in interviews. Nothing in
this document changes the engineering gates: no customer may rely on the Workbench for an engineering conclusion until the
qualification and platform gates in the objectives are met.

## 1. What we are taking to market

FFS Workbench is a web application for API 579-1/ASME FFS-1:2021 **Part 9 crack-like flaw assessments** with Annexes 9A–9F. Its
distinguishing shape is not the calculation but the **record of the engineering work**: immutable runs with fingerprints, a recorded
basis for every STEP input, review flags that say what the record still owes, append-only review events with an enforced
independence rule, comments, a workspace policy, worked equations in the report, a source-and-method qualification block in every
report, and a public engineering decisions register. The engine never issues an acceptance; the disposition is always "not
evaluated". That is the product's honesty and its sales argument: a consultancy can show a client and a reviewer exactly what was
done, by whom, from which evidence, under which rules.

Stage today: application 0.98.2, hosted private evaluation for the owner and two PEs, no qualified method, no paying customer.

## 2. Who already does this

| Vendor / product | Standards and Part 9 coverage | Delivery | Price | Who buys | Where they are strong | Where we differ |
|---|---|---|---|---|---|---|
| **Codeware INSPECT** | API 579 Parts 3–14; Part 9 Level 1 and 2, leak-before-break, automatic Part 3 screening, parametric studies, Excel integration | Windows desktop, subscription with support and updates | Quote only; one hour of training included per licence | Vessel designers who already own COMPRESS; owner-operator inspection groups | Breadth across every Part, mature vessel modelling, large installed base | Part 9 is one module of a design tool; no review workflow, no independence rule, no evidence flags, reports are calculation output |
| **Quest Integrity (Team Inc.) Signal FFS** | API 579 Level 1–3 and BS 7910 crack assessments; Annex 9H T-stress; weld-toe Mk factors; Monte Carlo and parametric fracture analysis; batch assessment of hundreds of flaws from inspection data | Windows desktop | Quote only; described as expensive in practitioner forums | Owner-operators and large integrity consultancies, often bundled with Quest's inspection and consulting | Authored under a principal author of API 579 (Ted Anderson); depth in fracture mechanics; inspection-data integration | Single-engineer desktop tool; no multi-user review record; priced for large operators |
| **Equity Engineering (E2G) SagePlus, PlantManager SAGE, eecWebTools** | API 579 Level 1–3 across all Parts, crack growth, ductile tearing; E2G is the principal author of the standard | Desktop (SagePlus) and cloud-native (PlantManager SAGE); 40+ web calculators | Quote only; training US$2,400 per course | Refiners and chemical operators with E2G consulting relationships | Authorship and authority; cloud platform already shipping; consulting plus software | Sold to operators and tied to E2G consulting; a consultancy competing with E2G is unlikely to standardise on its software |
| **TWI IntegriWISE and CrackWISE** | IntegriWISE: API 579 Level 1 and 2 for vessels, piping, tanks, boilers; CrackWISE: BS 7910 | Windows desktop, perpetual with paid updates; trial versions | Quote only | UK and Middle East consultancies and operators; TWI training attendees | BS 7910 authority; integrated with TWI training | API 579 Part 9 depth not the focus; desktop; no collaborative review |
| **Material ECA (Material Energies)** | BS 7910:2019 fracture, tearing and fatigue; **API 579 under development**; critical initial flaw solver; chained components | Cloud | Not published | Offshore and pipeline ECA practitioners | Modern web architecture; sensitivity handling | Our closest new entrant; BS 7910 first, API 579 later, no review record |
| **FFSpro (Fatigue Life LLC)** | API 579 Part 9 Level 1–3 FAD, brittle fracture MAT, remaining life | Windows desktop, version 3.8 (July 2025) | Not published | Individual practitioners | Low-cost specialised tool | Single user, no record keeping or review |
| **Hexagon Aspect Pressure Vessel (PV Elite), TANK** | API 579 integrated for re-rating, mainly metal-loss Parts | Desktop | Quote only | Vessel designers | Design-code breadth | Not a Part 9 tool |
| **Paulin Research FEPipe, NozzlePRO** | API 579 Level 1–3 driven by finite-element stresses | Desktop | Quote only | Stress analysts | FEA integration | Different job: stress analysis first, assessment second |
| **NASGRO (SwRI), AFGROW (LexTech)** | Crack growth and fracture with API 579 K solutions (AFGROW: pipelines; NASGRO: API 579 and ASME Paris equations) | Desktop | Consortium / licence | Aerospace, nuclear, pipelines | Crack-growth depth | Not FFS workflow tools |
| **In-house spreadsheets and Mathcad** | Whatever the firm built; one or two flaws at a time | Files | Engineer time (weeks to build, per a pipeline practitioner) | Every consultancy | Free, trusted by their author, infinitely flexible | **The real incumbent.** No independence, no version control, no evidence trail, dies with its author |
| Academic tools (FFS Master, cracked-cylinder OO software) | Part 9 subsets | Not distributed | — | — | — | Not competitors |

Two facts shape everything below. First, **the two most authoritative products are sold by the people who wrote the standard**
(E2G) or by a principal author (Quest). We cannot win on authority. Second, **no product on the list treats the review and issuance
of the assessment as the product**; they all treat the calculation as the product. That is the gap.

## 3. Market

Vendor market reports put the whole API 579 fitness-for-service market, services included, at roughly US$1.4–1.5 billion in 2024
growing near 8 % a year, with oil and gas the largest share. Software is a small slice of that and the reports' methods are not
visible, so treat the figure as directional only. No source gives a count of consultancies that perform crack-like flaw assessments;
the first interviews should produce our own estimate. The practical shape of the serviceable market:

- **Engineering consultancies** doing FFS for refiners, chemical plants, pipelines and power: a few hundred firms worldwide of 5–200
  engineers, each with 1–10 engineers who touch Part 9 work. They sell defensible reports, check each other's work, and are
  personally liable through their PEs. This is our first segment, as the owner confirmed.
- **Owner-operator integrity groups**: fewer, larger, slower to buy, already served by E2G, Quest and Codeware. Later.
- **Inspection and NDT companies** wanting to add FFS to inspection findings: a referral and partnership channel more than a buyer at first.

## 4. Positioning

**For engineering consultancies that must defend crack-like flaw assessments to clients and reviewers, FFS Workbench is the
assessment workbench that records the engineering, not just the number**: every input with its evidence, every review by an
independent engineer, every report carrying its qualifications, every decision traceable to the clause. Unlike design-code
add-ons and single-engineer fracture tools, it is built for the way a firm actually prepares, checks and issues an assessment.

Say plainly what it is not: not a replacement for the engineer's judgement, not an acceptance, not yet qualified for reliance. The
transparency is the pitch; overclaiming would destroy it with exactly the buyers we want.

Proof points we can show today: the decisions register (229 entries), the review independence rule and evidence flags, the
qualification block in every report, deterministic fingerprints, PostgreSQL and AWS deployment with Cognito and MFA, GitHub CI
on every change. Proof points we cannot show yet and must not imply: independent numerical qualification, PE acceptance of a
method, a paying customer, issued-report immutability (designed, not built).

## 5. Pricing hypothesis

Nobody publishes a price, so the market anchors are indirect: Signal FFS is called expensive by practitioners, E2G charges
US$2,400 for a course, Codeware sells annual subscriptions with support. The objectives already propose an annual firm subscription
with a seat allowance. Numbers to test, not to publish:

| Package | Hypothesis | Rationale |
|---|---|---|
| Design-partner pilot (2 firms, 2026–27) | US$5,000–10,000 for a defined six-month pilot, manual invoice | Pays for support time; proves willingness to pay; below a signature threshold at most firms |
| Firm subscription | US$9,000–15,000 per year including 3 active engineer seats, unlimited reviewer/read-only seats, support | A fraction of one assessment's fee; comparable to one desktop seat of the incumbents |
| Additional active seat | US$2,000–3,000 per year | Keeps small firms whole; grows with headcount |
| Dedicated environment | +US$3,000–5,000 per year | Our silo-per-firm cost is roughly US$75–90 per month plus operations ([FIRM_ACCESS_DESIGN.md](FIRM_ACCESS_DESIGN.md) §2) |

Do not build billing before learning how firms buy; invoice manually through the pilot year.

## 6. Channels and motion

1. **The two PEs** are the channel for the first firms: their own firms or contacts, introduced after the kickoff session in
   [ENTERPRISE_START.md](ENTERPRISE_START.md). Nothing else matters until two firms are using it on real anonymised cases.
2. **Founder-led selling** to consultancies: 5–8 interviews (practitioners, approvers, a buyer or IT lead) as the objectives
   already call for, converting the best two into paid pilots.
3. **Content that proves the method**, not advertising: published worked examples against the standard's Example 9.5 and the
   Demethanizer cases, the decisions register, a validation summary when PE qualification exists. This is what a reviewing PE
   searches for.
4. **Communities where these engineers already are**: Inspectioneering, API Inspection and Mechanical Integrity Summit, ASME PVP,
   API 579 training providers. A talk on "recording the review, not just the result" fits every one of them.
5. **Partnerships** with NDT and inspection firms that find the flaws and refer the assessment; later, with API 579 trainers who
   want a workbench for exercises.
6. **No paid acquisition and no public pricing page** until a method is qualified and a reference customer exists.

## 7. Phased plan, tied to the delivery gates

| Phase | Entry condition | GTM work | Exit evidence |
|---|---|---|---|
| **0. Design partnership (now)** | Hosted evaluation live; E-01/E-03 closed; E-04 first increment done | PE kickoff; two anonymised cases; interviews; positioning tested in conversation; this document refined | Two usable reference cases; a ranked issue list; a pilot capability list; the two PEs willing to introduce firms |
| **1. Paid design-partner pilots** | E-02 firm isolation built and independently checked; issuance built; a first qualified method domain | Two consultancies on dedicated environments; paid pilot agreements; weekly review cadence; measured preparation and review time | One paid engagement; a measured time saving (the objectives' 30 % hypothesis) or an honest failure; a reference willing to be named |
| **2. Controlled release to consultancies** | E4 operated service (staging, backup/restore, monitoring, named operator); procurement package | 5–10 firms; manual onboarding; capability statement, security summary, data and export policy; first conference talk | Renewal of the pilots; three references; support cost per firm known; no unresolved critical defect |
| **3. Broaden** | Repeatable onboarding; SBOM, penetration test, insurance | BS 7910 Section 7 (the comparable procedure, opens UK and offshore buyers); other Parts as the owner decides; owner-operators; SSO federation | Capability set named; second segment paying |

## 8. Messages and objections

| Objection | Answer |
|---|---|
| "We have spreadsheets that work." | Keep them for the arithmetic if you like; the Workbench records who checked what, from which evidence, under which clause, and shows the reviewer the open items before acceptance. Your spreadsheet cannot prove independence or survive its author leaving. |
| "INSPECT already does Part 9." | It does, as a module in a vessel-design tool bought by designers. We are built for the consultancy's review and issuance workflow, with every record immutable and every review by a different account. |
| "You are not E2G or Quest." | Correct, and we say so in every report: the source edition, the qualification status and the open questions are printed. Our two PEs are qualifying the pilot methods against independent cases, and the results will be published to customers. |
| "Is it qualified?" | Not yet for reliance; the capability list says exactly which methods are implemented, checked, and qualified for which domain. Nobody else prints that distinction. |
| "Our client data cannot go to the cloud." | Each firm runs on its own deployment and database with MFA in front; nothing is pooled. Local single-user mode exists for firms that cannot use any cloud. |
| "What about BS 7910?" | Comparable FAD procedure, on the roadmap once Part 9 is qualified; the architecture already separates engine, data and workflow. |

## 9. Prerequisites before any sale

- ASME/API permissions for reproduced tables and equations resolved (recorded as open in the objectives); counsel on contract,
  liability and jurisdiction; professional and cyber insurance decision.
- No claim of ASME certification, SOC 2, ISO or legal e-signature equivalence without the evidence.
- PE-approved semantics for review, conclusion and issuance ([REVIEW_ISSUANCE_DESIGN.md](REVIEW_ISSUANCE_DESIGN.md) decisions D-1–D-8).
- A platform/security owner named and budgeted; the firm access decisions P-1–P-4 taken.

## 10. What to measure

Interviews held and converted; cases prepared end to end by a PE without developer help; preparation and review time against the
firm's current process; defects by severity found by PEs; pilot invoices paid; renewal intent; support hours per firm; cost per
firm environment. Report these monthly alongside the engineering gates, never instead of them.

## 11. Risks

- **Authority gap**: the standard's authors sell competing software. Mitigation: radical transparency and PE-published validation.
- **Qualification takes longer than the pilots' patience.** Mitigation: a narrow first domain, chosen by the PEs, rather than all of
  Part 9.
- **Consultancies buy slowly and individually.** Mitigation: price under signature thresholds; sell to the approving PE, who owns the risk.
- **A larger vendor adds a review workflow.** Mitigation: speed, and the decisions register as a moat of recorded engineering reasoning.
- **Source-rights or liability terms stall the launch.** Mitigation: start the permissions and counsel work now, in parallel with Phase 0.

## 12. Next 30, 60 and 90 days

- **30 days**: PE kickoff held; two cases collected; eight interview targets named and four held; pricing hypotheses tested in
  interviews; E-02 and issuance implementation under way; permissions and counsel started.
- **60 days**: first qualified method domain named by the PEs; two pilot firms identified with permitted data; pilot agreement
  drafted; capability statement and security summary written from the existing designs.
- **90 days**: go/no-go for paid pilots against the E2/E3 gates; if go, two firms provisioned on dedicated environments and invoiced.

## Sources

Vendor and market pages read on 19 October 2026: Codeware INSPECT ([Part 9](https://www.codeware.com/products/inspect/api-579-part-9-level-1-and-2-crack-like-flaw-assessments/),
[features](https://www.codeware.com/products/inspect/api-579-1/), [support and licensing](https://www.codeware.com/products/inspect/inspect-support/));
Quest Integrity ([Signal FFS](https://www.questintegrity.com/software-products/signal-fitness-for-service/), [flyer](https://www.questintegrity.com/wp-content/uploads/2023/02/QI_Signal-Fitness-for-Service-Flyer-LTR.pdf));
Equity Engineering ([SagePlus](https://e2g.com/software/sageplus/), [PlantManager SAGE](https://software.e2g.com/sage/), [modules](https://www.software.e2g.com/sage/modules/));
TWI ([software products](https://www.twi-global.com/what-we-do/services-and-support/asset-management/fitness-for-service/software-products-fitness-for-service),
[IntegriWISE](https://www.twisoftware.com/software/integrity-management-software/integriwise/), [CrackWISE support](https://www.twisoftware.com/software-support/crackwise/));
[Material ECA](https://materialenergies.com/material-eca/) and its [introduction](https://materialenergies.com/introduction-to-material-eca/);
[FFSpro listing](https://www.thestructuralengineer.info/index.php/software/ffspro-software); Hexagon [Aspect Pressure Vessel](https://hexagon.com/products/pv-elite);
Paulin Research [API 579 insights](https://www.paulin.com/insights/api-579-fitness-for-service-advancements); [NASGRO](https://www.swri.org/sites/default/files/industries/nasgro.pdf) and [AFGROW](https://afgrow.net/);
market estimates from [Growth Market Reports](https://growthmarketreports.com/report/api-579-fitness-for-service-assessments-market) and [Dataintelo](https://dataintelo.com/report/api-579-fitness-for-service-assessments-market);
practitioner view of spreadsheets versus software in [Pipeline & Gas Journal](https://pgjonline.com/2011/07/18/an-applied-approach-to-crack-assessment/);
Signal FFS cost remark and Vindio mention in an [Eng-Tips thread](https://www.eng-tips.com/threads/api-579-brittle-fracture-assessment.393048/).
