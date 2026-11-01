# UI coverage audit — 1 November 2026

Reviewed local application 0.99.57 (application fdf01fe; request/HEAD 7c83aa6). Runtime logic is unchanged from deployed 0.99.56. This is an independent workflow and test-coverage audit, not engineering acceptance or an exhaustive verification of every input combination. Claude remains implementation owner. No application code or AWS data was changed.

## Results

The selected workflow run executed 76 tests: 75 passed and one deliberately failing negative control failed as designed. Two entries were earlier scratch probes: one stale-observation recovery passed and one permanently blocked walker failed. Therefore **74 original workflow tests passed, with no unexpected original-test failures**. The ten sample batches cover all 55 samples and retain their calculation-verdict and draft-persistence assertions.

The selection covered finder/search, home and navigation, projects, identity, membership, templates, comments/review/issuance races, sample journeys, saved studies, exports, tool records and revision/report/comparison workflows. This was a keyword-selected subset, not the full 255-test browser suite; not every authentication or calculator-specific test was rerun.

An additional independent probe opened **all 21 standalone tool destinations at both 1440px and 390px**. Both runs passed; no document-level horizontal overflow was detected. This checks navigation and layout, not every tool's numerical result or each control's accessibility. Initial probe attempts incorrectly used same-URL navigation and then a hidden phone sidebar; the final probe uses the actual Tools button and opens the mobile menu. Those setup failures are not app findings.

## Missing coverage worth adding

| Priority | Gap | Evidence and proposed test |
|---|---|---|
| High | Deployment with an already-open browser tab | The owner previously observed an old AWS interface without the finder after deployment; refreshing restored it. Current browser fixtures start fresh app processes and pages. Keep the old frontend loaded, upgrade the backend, and verify a clear update/reload path that preserves drafts. Version text alone must not imply the loaded frontend is current. |
| High | Interrupted saves and uncertain outcomes | Existing delayed-response tests cover stale results and late edits, but no offline/reconnect test was found. Interrupt a save before it arrives, and after the server commits but before the response arrives. Retry and verify no silent loss, duplicate issuance/comment/run, or false success. |
| High | Session expiry while editing | Initial login, logout and failed session-check tests exist. No browser scenario was found for expiring an active session during an edited draft or pending write, then reauthenticating. Verify draft retention, correct identity and no wrong-record save. Include the actual Cognito boundary in a disposable staging environment. |
| Medium | Two browser tabs editing the same record | Existing races predominantly navigate between records in one page. Add two authenticated tabs editing the same draft, stale revision submission, and membership revocation in the other tab. Require an explicit conflict/reload decision with unsaved text retained. This is missing scenario coverage, not a claim that backend revision checks are absent. |
| Medium | Safari and Firefox | The checked Playwright configuration specifies Chromium only. Repeat the critical create → enter → run → save → reopen → report workflow in WebKit and Firefox; verify downloads, dialogs and printed reports. |
| Medium | Complete keyboard/accessibility journeys | A few keyboard interactions and narrow layouts are tested, but no comprehensive accessibility scan or keyboard-only main workflow was found. Check focus after dynamic rendering, modal focus/escape, labels, validation announcements, 200% zoom and screen-reader access to result plots. |

These are test-coverage gaps and validation recommendations, not six reproduced software defects. No new actionable application defect was confirmed in the exercised workflows. Existing PE items H91, H92, H94 and H95 remain outside this UI audit's acceptance scope.

## Recommended next work

Prioritize the first three scenarios before adding more ordinary happy-path tests. The deployment-refresh scenario already has a user-observed symptom; the other two protect work when network/authentication conditions change. Then add the two-tab conflict scenario and a small cross-browser/accessibility smoke suite. Retain existing engineering route and numerical checks separately.

Evidence: [codex-ui-coverage-20261101](evidence/codex-ui-coverage-20261101/). Logs, JSON results and the exact final tool probe are included with hashes. Work ran in the isolated `.work/codex-review-09957` archive with disposable databases. The untracked owner document and earlier review were preserved. Review/evidence are uncommitted.
