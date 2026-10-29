# 0.99.56 — Test maintenance from Codex's closure review of 0.99.55

[Codex's closure review](CODEX_REVIEW_09955.md) of `d88a8a4` closed R-83 (23/23 independent race probes, including eight new composition
cases), answered the three review questions (no edge sequence loses the chosen target; Reply, Resolve and cancel are the only target
choices; keep the return to "New comment" after an uninterrupted reply) and cleared 0.99.55 for a fresh PE-evaluation deployment
preflight. It reported one P3 test-maintenance finding, R-84, from its full browser run. This increment repairs it. It changes one
browser test and no application file; this is the author's own implementation verification, not independent review
([CODEX_REVIEW_REQUEST_09956.md](CODEX_REVIEW_REQUEST_09956.md)). Engine 0.68.1 unchanged; inventory 2.0.52 (versions only). No
engineering assumption is added, so there is no new register entry.

## R-84 (P3): a starter test waited for a detached Next control after the page had reached Run

**Checked.** Confirmed from Codex's trace. In `tests/browser/samples.spec.cjs` the loop that walks a sample through the step guide
waited for either control, counted zero Run buttons, then clicked Next. Between the count and the click the journey re-rendered (a late
render of the previous step's effect took the page to Run), the Next button was detached, and the click retried the same selector with
the test's remaining budget, nearly four minutes, while the page showed "Ready to run". Codex's five isolated reruns of the unchanged
batch passed in 7–8 s each; the application and R-83 are not involved.

**Repair.** The Next click is bounded (10 s) and a failure is swallowed, so the loop's next pass re-evaluates the available action and
clicks Run when it is there; the twelve-pass guard, the sample verdict and the persistence assertions are unchanged. No fixed sleep was
added and the test timeout is unchanged. (Codex's suggestion followed.)

## Versions

Application 0.99.56; engine 0.68.1 (unchanged); templates 1.1.0; finder 1.0.1; inventory 2.0.52 (statuses unchanged). No schema change (14).
The deploy archive's runtime files are byte-identical to 0.99.55's (the version string apart); see the review request for the kit note.
