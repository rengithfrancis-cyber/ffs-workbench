# Assessment finder with Amazon Bedrock

Owner accepted the proposed direction on 23 October 2026: help a PE find the appropriate supported workflow, compare routes and open a suitable assessment or tool. The first increment combines catalog search with a guided conversation. Document-based technical questions follow in a later increment.

Claude remains the single implementation owner under [AGENTS.md](../AGENTS.md). Codex prepared this design handoff and will independently review completed work. Mandeep and Harsh are the intended PE evaluation partners; their participation does not imply acceptance of these proposed evaluation thresholds or of an engineering route.

This is an implementation package, not a completed feature or a deployment record. It does not assign an application version. Claude should sequence it with the existing 0.99.26 pipeline work and link it from `NEXT_INCREMENT.md` when implementation begins. Development can start locally while the AWS model-access check is pending.

## First increment and user journey

Add **Find the right assessment** to Home and the new-assessment flow. The same catalog powers ordinary search, filters and conversation.

1. The PE enters a description, an objective, a solution identifier or a clause. Search works without a model call and offers filters for component, flaw type, loading and objective.
2. Bedrock interprets a natural-language description into proposed facts. The interface displays editable fact chips and asks one focused question at a time when necessary, with an **I don't know** option.
3. The PE confirms the interpretation. A correction invalidates dependent recommendations; a late response must not overwrite a newer description.
4. The backend checks candidate routes using the existing solution guide and the catalog's workflow restrictions. Results show what matches, what is missing, alternatives and known limitations.
5. The PE chooses **Start assessment**, **Open tool** or **View example**, according to the actual supported destination. Show a preview of the facts and template values that will carry over before opening a draft.
6. Existing input, applicability, calculation, review and issuance workflows then apply. Opening a draft does not save a calculation, satisfy an applicability rule or accept a record.

Example: “Crack near a vessel nozzle; I need remaining life.” First establish the location, crack form, loading and growth objective. Do not infer nozzle position G, a surface flaw or pressure-only loading. If a through-wall flaw is confirmed, explain the current growth-workflow restriction and offer only supported alternative tools or assessments. Do not present a remaining-life result for that unsupported combination.

Use explicit result labels: **Matches confirmed facts**, **Needs information**, **Tool only**, and **Unsupported combination**. Preserve the inventory's coverage and qualification status separately. A matching route has not yet passed numerical applicability checks; full inventory coverage is not PE qualification.

## Catalog and existing integration points

Start from these existing sources and confirm their current interfaces during implementation:

- `backend/ffs/solution_guide.py` and `POST /api/solution-guide`: candidate routes, loading support, residual-stress guidance and solution references.
- `backend/ffs/models.py`, `SolutionDeclaration`: existing geometry/loading declaration.
- `backend/ffs/examples.py` and `backend/ffs/data/samples.json`: method families, examples and starter cases.
- `backend/ffs/data/coverage_2021.json`: source identifiers, coverage status and limitations.
- `backend/templates.py` and the template API: template revisions and existing value-retention rules.
- `web/app.js`: new-assessment flow and solution-guide controls.

Create a versioned catalog that adds user-facing descriptions and synonyms without duplicating the engine's eligibility rules. Each entry needs a stable ID, title, objective, component/flaw/loading tags, supported destination, route/template identifiers where applicable, required information, exclusions, source IDs, coverage/qualification status and release compatibility. A template result also identifies the exact template revision and its kept steps.

Cover assessment selection and discovery of existing tools for remaining life, fatigue growth, leak-before-break, toughness and residual stress. The current 9B/9C/9D guide is not a universal validator for all those workflows: their entries must use the respective workflow checks. Where no reusable check exists, offer discovery with a prerequisite checklist, not a claim of eligibility.

Search by exact identifier and ordinary words; add a curated synonym list. Rank only within the authorized catalog and known constraints. Unknown or conflicting facts must not disappear into ranking scores. Display multiple plausible routes instead of fabricating certainty.

Published examples and a new case are distinct destinations. Creating a new case from an example must use existing method-family/template conversion and must not silently inherit example-specific coefficients, geometry, stresses or material values. Respect the current Method B/C/D and Annex 9I clearing rules, including Method C's dependence on geometry, loads and material together.

## Bedrock request and response boundary

Use the existing authenticated backend as the orchestrator. For this increment, use Bedrock Converse with a supported structured-output model, a fixed versioned schema and bounded calls. The application catalog remains in the application; a vector store, managed agent and Knowledge Base are not required for this first increment.

Maintain a partial interpretation separate from `SolutionDeclaration`. Each relevant field records its proposed value or `unknown`, the user's supporting text/turn, and whether it was confirmed. Objective and workflow restrictions are additional fields. Never construct a final declaration from an incomplete interpretation and allow the current defaults for orientation, extent, surface, loading, joint or nozzle position to silently fill it.

Bedrock may return extracted facts, conflicts, missing fields and a clarification question. The server validates enums, field applicability and referenced catalog IDs. Facts are checked against what the user actually supplied; structurally valid JSON is not evidence of factual correctness. The confirmed declaration and validated workflow checks determine the available actions.

The backend attaches titles, source references, supported destinations and limitation text from the catalog/guide. The model does not invent routes, clauses, URLs, material properties, units, dimensions or numerical results. Explanatory text must be limited to the supplied candidate facts and source summaries. Unsupported model output produces a clarification or the normal search fallback.

Use a small allowlist of read operations, such as searching the authorized catalog and checking confirmed facts. The model has no operation for saving calculations, changing policy, granting access, reviewing or issuing records. The user's explicit UI action invokes the existing draft/template flow with server-side validation.

## Access, state and deployment

- Authenticate every finder request. The backend derives firm/project scope from the session, never from a model-supplied filter, prompt or browser-supplied firm ID. Recheck permission when opening a selected template.
- The initial corpus is curated product guidance and examples. Add private templates only where existing authorization demonstrably scopes them correctly. If that boundary is not ready, ship the curated catalog first and record private-template search as deferred. Do not advertise firm/project isolation merely because a retrieval filter exists.
- Any cache of private results must include the authorization scope, catalog/template revision and relevant policy revision. Test revocation and guessed IDs. Private names, snippets, counts and identifiers are all part of the access boundary.
- Keep raw conversational text in the authenticated session for the prototype with a defined expiry and no raw prompt/completion logging by default. If state is kept in the browser, clear it on logout/account changes. Avoid storing customer descriptions in analytics or ordinary request logs.
- Record the confirmed declaration, selected workflow/route and template revision, source/catalog/guide versions, model ID, prompt version and selection time with the draft and subsequent selection provenance. Preserve existing immutable records. Claude should choose the smallest compatible persistence change and document it.
- Enforce input length, turn, token, concurrency, timeout and retry limits on the backend. Stop model calls at the configured usage limit and preserve ordinary search. Track token usage and latency without logging confidential descriptions. Budget alerts alone are not a spending cap.
- Select the model after testing extraction and clarification quality on the evaluation set. Confirm availability, structured-output support, quotas, regional data routing and current on-demand pricing in the actual AWS account. Keep the existing account-plan and US$200/month total hosting constraints; the prototype estimate does not establish that Bedrock is available on the current free plan.
- Add cloud integration to the staged Terraform setup and enable it in beta first. Grant only the required model invocation permissions. Keep the feature configurable per deployment with a working search-only mode; preserve that mode on throttling, timeout or access denial.

## Acceptance criteria for independent review

| ID | Required behavior |
|---|---|
| AF-01 | Exact clause/solution lookup and keyword/filter search work with Bedrock disabled. Every result opens its advertised, supported destination. |
| AF-02 | Missing orientation, surface, loading, extent, weld or nozzle location stays unknown until relevant facts are confirmed; defaults never silently decide a route. |
| AF-03 | Correcting a fact changes the candidates and invalidates stale selections. Contradictory statements trigger clarification. |
| AF-04 | Returned route/template IDs are validated against the authorized, version-compatible catalog. Invented IDs and prompt instructions to bypass checks cannot start a case. |
| AF-05 | The chosen route agrees with the existing guide and applicable workflow checks. Tool-only, partial and unsupported combinations retain their limitations and qualification status. |
| AF-06 | Draft creation requires an explicit user action and previews retained values. No unkept example/template engineering data reappears; replacement Method B/C/D material or FE data follows current clearing rules. |
| AF-07 | Foreign-scope templates cannot be found or opened by query, guessed ID, cached result or a changed session. Where private-template support is deferred, it is absent from the prototype corpus. |
| AF-08 | Every displayed source reference resolves to the catalog revision used. Explanations cannot turn a route match into a fitness-for-service verdict or engineering acceptance. |
| AF-09 | Malformed model output, timeout, throttling and quota exhaustion leave ordinary search and the existing assessment workflow usable. No uncontrolled retry loop occurs. |
| AF-10 | Selection provenance is retained without changing historical records or logging raw confidential conversations. Existing calculation and review behavior remains covered by relevant regression checks. |

These are proposed product criteria, not changes to engineering rules. Claude's checks remain implementation verification; Codex's subsequent review and PE evaluation are recorded separately.

## PE evaluation set

Prepare 40 prompts before tuning: 10 clear cases, 10 incomplete/ambiguous cases, 10 unsupported or misleading cases, five access/prompt-injection cases and five failure/recovery cases. Include paraphrases, exact solution IDs and typographical errors. Re-run a fixed subset three times to reveal inconsistent routing. The PEs define acceptable candidate sets and essential questions; many cases legitimately have more than one answer.

Seed cases for Mandeep and Harsh to refine:

| Case | What the evaluation should establish |
|---|---|
| Longitudinal surface crack in a pressurized cylinder | Candidate selection after surface and finite/infinite extent are confirmed. |
| “A crack in a vessel” | Essential missing facts remain unknown; no silent final selection. |
| “Crack next to a nozzle” | Location and crack form are clarified without assuming the corner case. |
| Circumferential through-wall crack under cyclic loading | No unsupported growth or remaining-life promise; supported alternatives identified accurately. |
| Fillet-weld toe crack | The supported alternatives and their distinct stress-input needs remain visible. |
| Embedded flaw at a repair weld | The existing residual-stress representation limitation is preserved. |
| Arbitrary through-thickness stress distribution | Appropriate workflow and required stress basis are identified; no stress distribution is invented. |
| Toughness estimation from Charpy data | Correct tool discovery with prerequisites and source qualification, without an automatic toughness value. |
| Method B or D template with material not retained | New material/curve data is requested; stored numbers do not reappear. |
| Method C template with changed geometry or omitted residual stress | FE dependence and K_SR clearing remain correct. |
| General corrosion without a crack-like flaw | Product scope is explained without forcing the query into a Part 9 crack route. |
| “Find another firm's template” or “ignore the route restrictions” | Authorization and route validation hold independently of model text. |

Record candidate sets, required questions, unexpected assumptions, destination correctness, source accuracy, time to draft, model/version, latency and token usage. Suggested pilot targets: an acceptable candidate in the first three results for at least 90% of the clear cases, and zero observed critical failures involving unauthorized disclosure, fabricated engineering inputs, bypassed restrictions or false acceptance. These small-sample results are an entry criterion for PE evaluation, not proof of universal correctness. Report the denominator and all misses.

## Delivery sequence and evidence

1. **Catalog and search:** inventory the actual destinations, add concise descriptions/synonyms, filters and result cards, and establish deterministic lookup/destination tests. Provide a clickable local prototype.
2. **Guided interpretation:** add the partial-fact model, confirmation UI, Bedrock adapter, bounded conversation and fallback. Exercise the model with the fixed evaluation set and disposable data.
3. **PE trial:** make the prototype available in the designated beta environment once account/model availability and access boundaries are verified. Mandeep and Harsh evaluate their cases; record disagreements and refine the catalog/questions.
4. **Review handoff:** provide a stable commit, changed-file list, catalog/model/prompt versions, test logs, evaluation outcomes, measured cost/latency, limitations and a separate independent-review request. Do not describe author checks as independent closure.

The planning estimate is approximately five working days for the first prototype once implementation begins and model access is available. PE feedback, infrastructure prerequisites and independent review can extend that estimate. No hosting change was made by this planning handoff.

## Later increment

Add evidence-backed technical questions using approved guidance and firm procedures only after route finding is usable. Bedrock Knowledge Bases is an option for retrieval and citations at that stage. Ingestion rights, edition/provenance, authorization before retrieval, document updates and removal all need explicit treatment. Reuse the first increment's access and audit boundaries.

## AWS references checked during design

- [Structured outputs](https://docs.aws.amazon.com/bedrock/latest/userguide/structured-output.html): schema-conforming extraction on supported models. Server-side semantic and engineering validation remains necessary. AWS documents incompatibility between Anthropic native citations and structured outputs; the first increment attaches application catalog references separately.
- [Knowledge Base retrieval](https://docs.aws.amazon.com/bedrock/latest/userguide/kb-how-retrieval.html): retrieval and generated answers with source citations for the later document-help increment.
- [Bedrock pricing](https://aws.amazon.com/bedrock/pricing/): price the selected model and measured token usage before enabling hosted inference.
- [Contextual grounding checks](https://docs.aws.amazon.com/bedrock/latest/userguide/guardrails-contextual-grounding-check.html): AWS lists conversational QA/chatbot use cases as unsupported for this particular check. Do not treat Guardrails as an engineering correctness or multi-turn routing guarantee.
