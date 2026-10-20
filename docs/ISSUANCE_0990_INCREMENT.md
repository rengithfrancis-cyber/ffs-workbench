# Issuance of reviewed records — application 0.99.0

Application **0.99.0**, engine 0.44.0, schema **11**. First platform increment after the Annex 9A–9F coverage plan; second increment of the
[review-and-issuance design](REVIEW_ISSUANCE_DESIGN.md) (§6, enterprise review E-04). Implementation verification by the implementing author;
independent review requested. Every package keeps the application's disposition `not_evaluated`; the conclusion is the engineer's.

## What changed

- **Issuance rows and stored packages (schema 11, additive, append-only).** `POST /api/issuances/{record_type}/{record_id}` issues an accepted
  assessment, tool run or study: the row binds the record id and calculation fingerprint, the engine, application, governing-source hash and
  report template, the accepting review event and the history length, the policy revision and its checks frozen at issuance, the comment-thread
  counts, the recorded basis, the issuer, the firm reference and the engineer's conclusion (category plus text). The package HTML is rendered at
  issuance and stored with its SHA-256; the PDF is stored too when the renderer is available. `GET /api/issued/{id}/package.html|.pdf` serve the
  stored bytes with the hash in a header; `GET /api/issuances/{record_type}/{record_id}` lists the issuances with their supersession state and the
  rendition check. PostgreSQL workspaces at schema 10 migrate additively.
- **Rules (design D-5–D-8 applied pending the PEs):** only an accepted record; the issuer is an approver who did not save the record under the
  independence rule in force (a typed issuer in an open workspace is recorded as not verifiable); open comment threads block issuance when the
  policy blocks acceptance with them; a second issuance must name the one it supersedes with a reason.
- **Marks.** The issued package prints ISSUED (issuance id, issuer, date) in the running footer with an Issuance band; the report routes accept
  `?issuance=<id>` and otherwise print the latest issuance as a RENDITION that states whether a re-render under the current template, policy and
  data is byte-identical to the issued package; a superseded issuance prints SUPERSEDED. The run, tool and study reports print the same line;
  the project report cover counts issued packages. Report templates: engineering 2.25.0, run 1.2.0, tool 1.4.0, study 1.3.0.
- **Review card.** An Issuance section lists the packages (links to the stored HTML and PDF) and issues or supersedes from the accepted state.
- **Audit and access.** Every issuance writes `issuance_created` in the save's transaction; the four routes require sign-in in accounts mode
  (access matrix regenerated).
- **0.98.18 CI fix.** `docs/ANNEX9A_VALIDATION_RECORDS.md` is regenerated after the 0.98.18 manifest was frozen (the page lists the manifests, so it
  must be regenerated after a freeze); the ritual now ends with that regeneration.

## Verification

Manifest `docs/evidence/issuance-0990.json`: Python on SQLite and local PostgreSQL (including the schema 10 → 11 migration path), JavaScript
units, API contracts and the full browser suite (new `tests/browser/issuance.spec.cjs`). `tests/test_issuance.py` covers the binding, the
byte-identity of the served package, the rendition after a policy revision, supersession, the refusals (unaccepted, author, reviewer, open
threads, missing reason), tool-run and study issuance, the open-workspace typed issuer and the append-only store.

## Next

The PEs' decisions D-1–D-8; then the remaining design rows (study and tool-run flags, administrator role, project membership) and the
firm-access plan, in the order the owner sets.
