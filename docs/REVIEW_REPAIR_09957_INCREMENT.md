# 0.99.57 — Test diagnostic from Codex's closure review of 0.99.56

[Codex's closure review](CODEX_REVIEW_09956.md) of `1fb51cf` closed R-84 and raised no finding. It noted one convenience: the 0.99.56
repair swallows a failed Next click broadly, so a real navigation defect would be diagnosed at the final verdict assertion rather than at
the click that failed, and suggested preserving a caught-error diagnostic. The owner asked for it as a test-only increment on 28 October
2026. This increment changes one browser test and no application logic (version strings and the inventory hash only); this is the author's own implementation verification, not
independent review ([CODEX_REVIEW_REQUEST_09957.md](CODEX_REVIEW_REQUEST_09957.md)). Engine 0.68.1 unchanged; inventory 2.0.53
(versions only). No engineering assumption is added, so there is no new register entry.

## The diagnostic

In `tests/browser/samples.spec.cjs` every caught Next click is recorded as a Playwright annotation (`caught-next-click`: sample, pass
number, first line of the error) and kept in a list. A walk that never reaches Run now fails immediately after the twelve-pass guard with
that history in the message, before any verdict assertion, and the verdict assertion carries the same history when there is one. The
bounded click, the guard, the verdict and the persistence assertions of 0.99.56 are unchanged; no waiting was added.

**Fault injection (scratch copies of the test, not committed):** with one forced stale Run observation on sample 39, the batch passes and
reports one `caught-next-click` annotation; with Run hidden from the branch decision and every Next click rejected, the walk fails with
"Run was not reached in 12 passes; caught Next clicks: … pass 1 … pass 12 …" rather than at the verdict.

## Versions

Application 0.99.57; engine 0.68.1 (unchanged); templates 1.1.0; finder 1.0.1; inventory 2.0.53 (statuses unchanged). No schema change (14).
No deployment kit was built: nothing in the runtime changed except version strings, and 0.99.56 is the live PE-evaluation release
([AWS_DEPLOYMENT_09956.md](AWS_DEPLOYMENT_09956.md)).
