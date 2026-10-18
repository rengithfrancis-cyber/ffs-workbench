# Mobile sidebar drawer (P1-6) — application 0.66.0

Application **0.66.0**. Backend, engine, inventory and all saved-record formats are unchanged — a frontend layout increment (web/index.html, web/styles.css, web/app.js).

**Owner context:** P1-6 from docs/DEMO_READINESS_TODO.md ("tablet/mobile sidebar", sized S), the next queued demo-readiness item.

## What changed

- **Phones (≤ 720 px):** the sidebar no longer stacks above the page. It is hidden behind a **☰ menu button** in the top bar (`aria-expanded`/`aria-controls` wired) and opens as a block drawer; choosing any button or link inside it closes the drawer. All sidebar behaviour at desktop widths is untouched.
- **Tablets (721–768 px):** a new breakpoint narrows the fixed sidebar to 200 px so the two-column workspace keeps usable width (the 0.56.1-era 1120 px breakpoint handled larger tablets already).

## Checks (implementation verification)

- **Browser:** the `workflows.spec.cjs` layout test now sweeps **1440/1024/768/390 px** for overflow on four tabs, and asserts the drawer cycle at 390 px (hidden → open via the button → closed by choosing a sidebar item) plus the button hidden and sidebar restored at desktop width. All other specs' 390 px overflow checks pass with the drawer closed.
- **Full counts and freeze:** see `docs/evidence/sidebar-0660.json`.

## Known limits

- The drawer pushes content (block layout) rather than overlaying it; an overlay with a scrim is a possible refinement. P1-1, P1-2 and P1-4 remain open.
