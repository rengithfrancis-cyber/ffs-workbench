# Inputs the route cannot use are greyed out — application 0.92.1

Application **0.92.1**, engine 0.43.0 (unchanged), workspace schema 10 (unchanged), coverage inventory 1.68.0 (version only).
Owner request (2026-10-18): "add to the decision registry and proceed. Based on options selected can we blank out things that are
not relevant so users don't configure things that are not needed."

## Decision register

- **EDR-D14 — open owner decision:** the sub-size Charpy convention. The printed Eqs. 9F.1–9F.4 and the owner's Kmat workbook
  disagree on the energy ratio and on the sign of the transition-temperature shift; 9F.2.2(a)(2) supports the workbook's sign.
  Until the owner decides, the product uses the printed equations, prints the conflict on every conversion, and the converter
  feeds no calculation automatically. Listed in the triage and in the plan's owner decisions.
- **EDR-H27** — the greyed-out inputs (below).

## What changed

### Relevance rules (backend/ffs/relevance.py; EDR-H27)

`input_relevance(request)` reads the request as entered (it may be incomplete) and returns, for each Assessment input, whether
the selected route uses it and why not:

| Input | Greyed out when |
|---|---|
| Inside radius | flat plate, embedded crack in a plate, nozzle corner, bar or bolt, fillet-weld toe |
| Pressure | flat plate, embedded crack, nozzle, bar or bolt, fillet-weld toe; outside-surface sphere crack with a stress polynomial; the outside-surface report templates when the interaction is not the published example |
| Crack depth | through-wall crack (cylinder template, plate, sphere) |
| Half-length | 360° or infinite-length crack; nozzle corner, bar or bolt, ring-stiffened cylinder |
| Uniform residual stress | a residual profile (polynomial, Annex 9D, Example 9.5) is selected |
| Supplied toughness | a toughness method calculates Kmat |
| Temperature | the toughness method does not use it and there is no component check, remaining life or load case |

`POST /api/input-relevance` exposes it.

### Proof

`tests/test_input_relevance.py` perturbs every greyed-out input on every route (all templates and their through-wall and
infinite variants, circumferential, sphere, plate, embedded, nozzle, bar, ring and fillet branches, and a Master Curve case) and
requires Lr, Kr, ξ, the FAD status and completeness, Kmat and the applicability result to stay identical; it also requires every
input to be used on at least one route. Two corrections came out of this before release: for an inside-surface sphere crack with
a stress polynomial, pressure acts as crack-face pressure, so it stays active; and with the published-example interaction (the
template default) every geometry, load and yield input decides whether the source's ξ/Φ may be reused, so none of them is
greyed out in that mode (the browser suite caught this one; the perturbation test now includes that mode).

Existing browser specs that typed into inputs their route does not use now use a `fillInputs` fixture that checks such an input is
greyed out with its reason and skips it; two specs that changed the outside-template pressure in table mode now assert it is
greyed out instead. Applying relevance updates the inputs in place rather than re-rendering, so typing is never interrupted (a
re-render race found by the load-case spec).

### Web form

The Assessment form disables and dims each unused input, labels it "not used" and prints the reason under it; a note above the
form says how many inputs are greyed out and that their values are kept. Relevance is recalculated when the route changes
(geometry, crack type and length, shape, loading, surface, toughness method, residual mode, FAD interaction mode, component,
remaining life, load cases).
