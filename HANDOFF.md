# Session handoff — 25 October 2026 (updated after 0.99.49)

Short handoff for continuing in a cloud session. The authoritative history is [docs/NEXT_INCREMENT.md](docs/NEXT_INCREMENT.md); read [CLAUDE.md](CLAUDE.md) and [AGENTS.md](AGENTS.md) first.

> **Ownership, 24 October 2026 (owner's answer):** the **local session** is the single implementation owner from here on; the cloud
> session that delivered 0.99.32 has stopped. A future cloud session must not implement unless the owner hands this note back to it;
> fetch `main` first and read the latest NEXT_INCREMENT entry. Current work: the partial-entries plan
> ([docs/CLAUDE_PARTIAL_COMPLETION_PLAN.md](docs/CLAUDE_PARTIAL_COMPLETION_PLAN.md)) after 0.99.33 (official errata), then the UI
> remediation plan ([docs/CLAUDE_UI_REMEDIATION_PLAN.md](docs/CLAUDE_UI_REMEDIATION_PLAN.md)).

## Roles (still in force)

- Claude is the temporary **single implementation owner** (AGENTS.md active exception). Codex does independent reviews and the AWS operations; it does not edit implementation files.
- Validating your own changes is implementation verification, not independent review. Say which one it is in every record.
- Every increment adds its assumptions to [docs/ENGINEERING_DECISIONS_REGISTER.md](docs/ENGINEERING_DECISIONS_REGISTER.md) (latest: EDR-H92).

## Done

- **0.99.32** project membership and visibility (firm access design §3): restricted projects, project roles, a project check on every record route (`backend/access.py` `PROJECT_CHECKS`, ACCESS_MATRIX.md column), schema 14, Members & access… on the project card ([docs/PROJECT_MEMBERSHIP_09932_INCREMENT.md](docs/PROJECT_MEMBERSHIP_09932_INCREMENT.md), EDR-H71). Review requested: [docs/CODEX_REVIEW_REQUEST_09932.md](docs/CODEX_REVIEW_REQUEST_09932.md). Coverage inventory not rebuilt (needs the source PDF; coverage unchanged).

- **0.99.31** (`e374af9`, committed on the local machine while 0.99.32 was in progress): the PE comments of 24 October 2026, C-1 to C-6 ([docs/PE_COMMENTS_09931_INCREMENT.md](docs/PE_COMMENTS_09931_INCREMENT.md), EDR-H70, inventory 2.0.28), after Codex's partial-completion plan (`1eeee0d`, [docs/CLAUDE_PARTIAL_COMPLETION_PLAN.md](docs/CLAUDE_PARTIAL_COMPLETION_PLAN.md)). The cloud session's membership work was renumbered from 0.99.31 / EDR-H70 to 0.99.32 / EDR-H71 on top of it. **Two sessions implemented at the same time; AGENTS.md wants one implementation owner, so run one session at a time (fetch `main` first).**
- **0.99.30** (`57f9b86`, pushed): fixes for Codex's 0.99.27–0.99.29 review: R-42 and R-45 to R-49 ([docs/REVIEW_FIXES_09930_INCREMENT.md](docs/REVIEW_FIXES_09930_INCREMENT.md)). Inventory 2.0.27, engine 0.61.0, schema 13. Evidence: `docs/evidence/reviewfixes-09930.json`.
- Closure review requested: [docs/CODEX_REVIEW_REQUEST_09930.md](docs/CODEX_REVIEW_REQUEST_09930.md).
- This commit also adds two Codex-authored cloud-operations records: `docs/AWS_DEPLOYMENT_09925.md` (new) and `docs/PE_EVALUATION_LAUNCH_PLAN.md` (updated). They are operations records. Don't rewrite them.

## Next

1. **Codex's closure review of 0.99.33–0.99.40** ([docs/CODEX_REVIEW_09933_09940.md](docs/CODEX_REVIEW_09933_09940.md)) did **not** accept closure: R-50–R-66. 0.99.41 fixed R-50–R-56, R-58 and R-59; 0.99.42 fixed R-57 and R-60–R-66. Status per finding: [docs/CODEX_REVIEW_09933_09940_REPAIR_STATUS.md](docs/CODEX_REVIEW_09933_09940_REPAIR_STATUS.md). Codex's closure review of 0.99.41–0.99.42 was interrupted by its usage limit; its notes are in `docs/evidence/codex-review-09941-09942-partial-20261024/` and 0.99.43 repairs every issue they name. 0.99.44 repairs the ten findings of a multi-agent code review of 0.99.43 the owner ran before deploying ([docs/REVIEW_REPAIR_09944_INCREMENT.md](docs/REVIEW_REPAIR_09944_INCREMENT.md)). Codex's closure review of 0.99.41–0.99.44 ([docs/CODEX_REVIEW_09941_09944.md](docs/CODEX_REVIEW_09941_09944.md)) closed everything except R-60, and reported R-67–R-69 (P2), all repaired in 0.99.45 ([docs/REVIEW_REPAIR_09945_INCREMENT.md](docs/REVIEW_REPAIR_09945_INCREMENT.md)). Codex's review of 0.99.45 ([docs/CODEX_REVIEW_09945.md](docs/CODEX_REVIEW_09945.md)) closed R-67 and R-69 and reported R-70, repaired in 0.99.46 ([docs/REVIEW_REPAIR_09946_INCREMENT.md](docs/REVIEW_REPAIR_09946_INCREMENT.md)). Codex's review of 0.99.46 ([docs/CODEX_REVIEW_09946.md](docs/CODEX_REVIEW_09946.md)) closed R-70 and reported R-71 (fixed-length lists), repaired in 0.99.47 ([docs/REVIEW_REPAIR_09947_INCREMENT.md](docs/REVIEW_REPAIR_09947_INCREMENT.md)). Codex's review of 0.99.47 ([docs/CODEX_REVIEW_09947.md](docs/CODEX_REVIEW_09947.md)) closed R-71, R-68 and R-60. Codex's finder finding ("crack" returns zero results) is repaired in 0.99.48 ([docs/FINDER_GENERIC_09948_INCREMENT.md](docs/FINDER_GENERIC_09948_INCREMENT.md)); review requested: [docs/CODEX_REVIEW_REQUEST_09948.md](docs/CODEX_REVIEW_REQUEST_09948.md). The owner's feedback document of 28 October (docs/evidence/owner-feedback-20261028/) is answered in 0.99.49 ([docs/OWNER_FEEDBACK_09949_INCREMENT.md](docs/OWNER_FEEDBACK_09949_INCREMENT.md)); review requested: [docs/CODEX_REVIEW_REQUEST_09949.md](docs/CODEX_REVIEW_REQUEST_09949.md); commit Codex's answer unchanged and on its own. The 0.99.30 and 0.99.32 reviews are also still outstanding.
2. **Correction to the earlier handoff:** the two owner plans of 24 October are **not** fully delivered. The partial-completion plan left P3 (saved-assessment a/c > 1 and long crack) and P4 (other semi-elliptical routes) open; the four KCSCLE/RCSCLE rows are partial again ([docs/CRACK_FRONT_ROUTE_MATRIX.md](docs/CRACK_FRONT_ROUTE_MATRIX.md)). The UI plan had nine findings partial after independent review (repaired in 0.99.41/0.99.42, awaiting review) ([docs/UI_REMEDIATION_STATUS.md](docs/UI_REMEDIATION_STATUS.md)). Codex's review of 0.99.33–0.99.36 was committed unread inside 0.99.37; read and commit every Codex file on its own before implementation commits.
3. Owner/PE items: PE confirmation of EDR-H72–H82 (the two owner decisions, the corner-crack reading of 9.2.2(e)(1)(iv) and the crack-front endpoint tie rule in particular; latest EDR-H92 (EDR-H91 σmsys floor and EDR-H92 pressure-method adoption in particular); PE view on refusing an ambiguous derived template declaration); Bedrock model access and cost; the tabled beta stand-up.
4. Known remaining scope: P3 and P4 above; finder search of private templates is deferred.

## Gotchas

- **Source PDFs, .xlsx workbooks and .pptx are gitignored** (`*.pdf`, `*.xlsx`, `*.pptx`), so a cloud checkout doesn't have the API 579 / PTB-14 sources. Don't invent clause text or coefficients. Where a change needs the source, defer it to the local machine or use what is already in the repo (`backend/ffs/data/`, `docs/workbook_option_map.json`).
- **Never open `data/workbench.sqlite`.** Tests and probes use throwaway data. Set `FFS_DB_PATH` to a temp path *before* importing the app.
- Setup: `python3 -m venv .venv && .venv/bin/python -m pip install -r requirements-dev.txt`; `npm ci && npx playwright install chromium`. Tests: `.venv/bin/python -m pytest tests`, `npm run test:unit`, `npm run test:browser`.
- **Git:** ordinary commits and pushes to `main` are allowed. **No version tags, GitHub releases or Dependabot merges without the owner's approval.**
- **AWS:** apply nothing and call no model. The live `ffs-pe-eval` service is operated by Codex at the owner's request.
- Commit messages follow `FFS Workbench 0.99.N: <summary>`. Each increment updates README, NEXT_INCREMENT.md, the EDR and an `*_INCREMENT.md` note, and freezes its verification JSON under `docs/evidence/`.
- **Cloud sessions without PyPI/npm** (24 Oct): FastAPI, Starlette, httpx, httpcore and psycopg can be cloned from their GitHub tags and put on `PYTHONPATH`; the image's Python 3.13 fails one frozen float fixture in `test_saved_studies` (also on the unchanged baseline); PostgreSQL 16 is installed (run it as the `postgres` user with its data under `/var/lib/postgresql`); the image's Playwright works through a local `node_modules/@playwright/test` shim. CI (`gh workflow run ci.yml --ref <branch>`) is the canonical Python 3.11 run.
- Local Claude memory (`~/.claude/...`) is not in the repo. The rules that matter are in this file and in CLAUDE.md/AGENTS.md.
