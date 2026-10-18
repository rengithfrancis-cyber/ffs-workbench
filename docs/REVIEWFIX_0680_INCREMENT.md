# Codex review fixes F1/F2 and Q1 — application 0.68.0

Application **0.68.0**, hole calculator **1.1.0**, ring calculator **1.2.0**. Engine (0.31.0), applicability register (0.20.0) and all saved-record formats are unchanged; saved-assessment ring blocks remain internal-pressure only, so no stored result is affected.

**Owner context:** the owner relayed [the Codex review of 0.60.0–0.67.0](CODEX_REVIEW_0600_0670.md) and directed that its two confirmed findings be fixed before the three decided work streams (P1-1 formatting, P1-4 tool-run persistence, Level 3 Method B). This increment fixes F1 and F2 and resolves source question Q1. This is my own implementation of an independent reviewer's findings — the fix verification below is not an independent review of the fixes.

## F1 — hole reference-section boundary (was HTTP 500)

Eq. 9C.46's α = 2ac/[t(2a+t)] reaches 1 inside the K-solution limits (a = 0.5, c = 2, t = Rh = 1), where Eq. 9C.27 divides by 3(1 − α). `backend/ffs/hole.py` now refuses **α ≥ 1 − 1e-12** with a zero-ligament message before the division; nothing is clamped and no finite result is fabricated. The API returns 422 with that message (it previously crashed with ZeroDivisionError → HTTP 500). The tc1/tc2 α forms (9C.41/9C.42) are structurally < 1. Register: **EDR-C81**.

## F2 — vacuum-ring reference stress (hoop term)

PDF 789 prints σmc = pRi/t "**with an internal pressure**" (Eq. 9C.82) and σmc = 0 "**otherwise**" (Eq. 9C.83) — re-read on the rendered page this increment. `backend/ffs/ring.py` now takes **σmc = 0 for the external-vacuum configuration**; |Δp| enters only the stress intensity. The 0.61.0 rationale ("σmc enters Eq. 9C.78 squared, so the sign does not matter") was wrong: 9C.78 contains the cross term (σmc − Z·Pm)², so the old substitution could understate σref whenever Pm ≠ 0 (Codex's reproduction: σref 4116.1 → 4411.4 psi at Pm = 2250 psi). Internal-pressure results are byte-identical. The result's equation list now names the branch actually used (9C.82 or 9C.83), and the vacuum note states the reference-stress basis. Register: **EDR-C77 corrected** (the entry records the wrong earlier rationale rather than erasing it).

## Q1 — one-crack finite-width convention

The instruction above Eq. 9B.117 (PDF 541) says "set n = 2 for two cracks and n = 1 for one crack (see paragraph 9B.4.3.2(c))", and 9B.4.3.2(c) is the Eq. 9B.120 one-crack estimate. Read literally and as cross-referenced, the one-crack K evaluates fw with **n = 1** and then applies the 9B.120 factor. The calculator now does that; 0.60.0–0.67.0 always used n = 2, which is conservative inside the (Rh + c)/W < 0.5 domain (fw grows with n because W − c − Rh > 0) and identical for infinite width (fw = 1), which is why every published regression was unaffected. No finite-width one-crack benchmark exists in the supplied PDF; the new test assembles fw(n = 1) by hand from Eq. 9B.117. Register: **EDR-C82**.

## Also in this increment

- `docs/NEXT_INCREMENT.md`'s stale "169 EDR entries" count corrected (the register held 170 rows; it now holds 172) — the counting discrepancy Codex flagged.
- The hole and ring tool guide text states the n-convention and the vacuum reference basis.
- The owner's decisions on P1-1/D3 (four significant figures for display, full precision retained; one K/Kmat unit per page; collapse long explanations, keep errors/applicability visible), P1-4 (immutable versioned tool-run records, server-verified, no recalculation on reopen) and Level 3 Method B (explicit material-specific FAD option, existing curve stays default) are recorded in `docs/DEMO_READINESS_TODO.md`; those are the next three increments in order.

## Checks (implementation verification — not an independent review)

- **Python:** 565 tests (was 562): F1 below/at/above-boundary engine tests plus the API 422 on Codex's exact reproduction; the F2 nonzero-Pm vacuum regression assembles the printed 9C.77–9C.84 chain independently with σmc = 0 and confirms the old substitution understated σref; the Q1 test assembles fw(n = 1) from Eq. 9B.117 by hand and checks the full one-crack K end to end, with the two-crack path unchanged.
- **JavaScript:** 59 unit tests; 9 frontend/API contracts.
- **Browser:** `ring.spec.cjs` asserts σmc = 0, the 9C.83 equation tag and the basis note under vacuum; `hole.spec.cjs` drives the α = 1 geometry through the page and asserts the ligament refusal.
- **Full counts and freeze:** see `docs/evidence/reviewfix-0680.json`.

## Known limits

- F2's fix follows the printed 9C.82/9C.83 branch; whether the zero-hoop reference is the right collapse model for external pressure (as opposed to a buckling-interaction treatment outside Part 9) remains with the qualified engineer (EDR-C77).
- Q1's n = 1 reading lowers one-crack finite-width K relative to 0.60.0–0.67.0 (which was conservative); the engineer confirms the convention (EDR-C82).
- Codex's EDR triage priorities (its §"EDR review priorities") are a review backlog, not code defects; they remain open.
