# Open-item close-out: tool summaries, dark theme, shortcuts, onboarding, changelog, About, Table 9D.1 — application 0.79.0

Application **0.79.0**, engine **0.35.0** (coverage inventory 1.53.0). Owner request 2026-10-17: "finish everything that is open".

## What changed

### P1-4 — tool result summary sentences (web/app.js)

Every tool result card (all 16 tools) opens with one sentence above its detail tables: the FAD tools state Lr, the cut-off and
Kr at each crack-front point with the envelope status; crack opening area states both surfaces and the plasticity factor;
fatigue growth states the final flaw size, the stop reason and the remaining-life status; leak-before-break states the
critical half-length, the LBB flaw status and its leak area; Level 1 states the measured against the allowable length. Each
sentence ends "Numerical check only; disposition not evaluated."

### P1-5 — report audit per crack type

A scripted audit (`.work/verification/polish-0790/report-audit.log`) regenerates the engineering report of every demo run
(cylinder surface, through-wall recategorized, remaining life, LBB, circumferential, sphere, plate, embedded, nozzle, bar,
ring, fillet, Demethanizer cases) and every project report: all render, all reproduce their worked equations, all walk
STEPs 1–12 in order with consistent page numbering. The cover, contents, flaw sections, FAD figures, method notes and the
prototype notice were already in place (0.38.0–0.75.0).

### P2-1 — dark theme (web/styles.css, index.html, app.js)

The stylesheet now runs on tokens throughout (188 colour literals remapped: paper, background, hairlines, borders, text
greys, chip and status colours, shadow). A dark token set applies under the system preference, or through the new **Theme**
control in the sidebar (System / Light / Dark, remembered per browser as `data-theme` on the document). Inline SVG charts and
schematics take their ink, grid and wall colours from the tokens under the dark theme; native controls use `color-scheme:
dark`. Printed reports are unaffected (their own stylesheet).

### P2-2 — keyboard shortcuts and focus states

⌘/Ctrl+Enter runs the current inputs; ⌘/Ctrl+S saves the draft, or the run when no draft is open. Every control shows a
visible `:focus-visible` outline in the accent colour.

### P2-3 — onboarding

A non-blocking "Getting started" card with four steps on the Home dashboard, shown until dismissed (per browser).

### P2-4 — in-app changelog (backend/development.py)

The Development & verification area gains a **What's new** tab. The list is parsed from the README's per-version
paragraphs (version, title, context, summary and the linked increment record), newest first, through `/api/development`.

### P2-5 — branding and About

An **About** dialog (sidebar) shows the application, engine, standard edition, workspace and database, the prototype notice
and the shortcuts; the favicon and logo were refreshed in 0.76.0. The product name stays "FFS Workbench" pending the owner's
decision.

### Annex 9D — Table 9D.1 heat input by process (backend/ffs/residual_9d.py; EDR-C93)

For the 9D.5.1 distribution the heat input may be taken from Table 9D.1 (kJ/in) or 9D.1M (J/mm) by welding process (SMAW,
SAW, GTAW, GMAW), material family and bound (average or upper bound) when the procedure is unknown, as 9D.5.1(a) allows; the
source and value are recorded. Tool defaults (typical modulus) were done in 0.78.0.

## Still open by decision, not by code

- The outside-surface report-reproduction templates (CD1-2, CD2-2, AB1-2, AB2-2) keep uniform residual stress only: their
  printed primary vectors are substituted unchanged and the physical origin of that coordinate is an engineering question
  (see `backend/ffs/outside_examples.py`); an Annex 9D profile would need that datum stated by the assessing engineer.
- Figure 9.19 note 3 (a higher cut-off for redundant components, 9C.2.5.2(b)) is a project judgement and is not applied.
- The product name is the owner's decision; the Codex review of 0.74.0–0.79.0 is the reviewer's.
- The register (189 entries) remains open for engineering verification.

## Checks (implementation verification — not an independent review)

- Python 622 (Table 9D.1 lookup and refusals; changelog parsing), JavaScript 62, contracts 9, browser 119 (new
  `p2-polish.spec.cjs`: getting-started card, theme persistence, About dialog, ⌘/Ctrl+Enter, typical modulus, COA summary
  sentence, What's new tab) on the final tree; dark-theme screenshots of Home, Assessment and the COA tool reviewed.
  See `docs/evidence/polish-0790.json`.
