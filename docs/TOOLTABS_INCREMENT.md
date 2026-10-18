# Grouped tool tabs (P1-7) — application 0.64.0

Application **0.64.0**. Backend, engine, inventory and all saved-record formats are unchanged — this is a navigation-markup increment.

**Owner context:** P1-7 ("group the tool tabs — menu or category row") was raised in the 0.56.1 user-perspective walkthrough and deferred by the owner ("finish the gap first"). The gap plan completed in 0.63.0, so this is the next queued item.

## What changed

The single flat **Tools** row of 16 tabs in `web/index.html` is now four labelled categories, using the tab-group-label separators that already existed for the Assessment/Records rows (no CSS or JS changes):

| Category | Tabs |
|---|---|
| Screening & life | Level 1 screening · 9.4.2, Fatigue growth · 9F.5, Crack opening · 9E, Leak-before-break · 9.5.2 |
| Cylinders | Infinite crack · KCSCLL1, Through-wall cracks, Circumferential crack, Ring-stiffened crack |
| Plates & spheres | Plate crack, Plate with hole, Embedded crack, Sphere crack |
| Attachments & general | Nozzle crack, Bar / bolt crack, Fillet weld crack, Arbitrary stress · 9B.14 |

The **category row** was chosen over a menu: every tool stays one click away and visible, tab identities (`data-tab`), names and handlers are untouched, and the existing narrow-width behaviour (labels hidden, row scrolls) needs no new code. Tab names and order within the row changed only in grouping (LBB moved beside the other screening/life tools; the sphere tab beside the plates).

## Checks (implementation verification)

- **Browser:** `tests/browser/workflows.spec.cjs` asserts the four category labels and the 16-tab count, and the existing 1440/1024/390 px overflow checks still pass; every tool spec still opens its tab by name through the shared `tab()` fixture.
- **Full counts and freeze:** see `docs/evidence/tooltabs-0640.json`.

## Known limits

- Flex wrapping can break a category across lines at mid widths; the labels keep the grouping legible. A dropdown "Tools" menu (decision D4) remains an option if the owner prefers it.
