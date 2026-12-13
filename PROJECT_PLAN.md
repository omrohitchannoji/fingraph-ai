# Agentic GraphRAG implementation plan and progress tracker

Created: 11 December 2026

## Purpose

Complete the original Agentic GraphRAG System for Financial Risk and Compliance idea as a reproducible, evidence-grounded portfolio application. An investigator should ask a question, an LLM should choose validated tools and inspect their results, and the system should combine semantic transaction retrieval with graph evidence to produce a cited answer.

Preserve the CDAC hackathon work and first-place achievement. Demonstrate engineering through functioning integrations, reproducible examples, tests, and measured evaluation. Synthetic risk signals are investigation leads, not proof of financial crime or regulatory violations.

## Current status and authorization

- [x] Review the existing implementation and identify major gaps.
- [x] Explain the existing data sources and recommend a new deterministic synthetic dataset.
- [x] Create this implementation plan and progress tracker.
- [x] Receive the user's explicit instruction to begin implementation (11 December 2026).

**Current phase:** IBM sample loaded and initial 40-question retrieval/graph benchmark recorded. Independent evaluation and live Bedrock verification remain pending.

### Authorized local-readiness batch — 13 December 2026
User deferred Bedrock model/region/budget decisions and asked to focus elsewhere.
1. [x] Read-only AWS preflight: credentials authenticate via STS, configured region us-east-1, model unset. No account identifiers/credentials printed; no inference or resource provisioning. Added optional identity verification to check_aws.
2. [x] Applied FinGraph AI branding to dashboard wordmark, browser title, frontend package, API title and README; updated evaluation wording. TypeScript/Vite production build verified.
3. [x] Projection failures now return safe JSON 503 across evidence endpoints; startup/refresh logs show exception type without sensitive details. Unicode authorization values are rejected safely. Injected-dependency HTTP checks verify health, auth/input validation and investigation slot recovery; all 26 API/core/import checks passed. Restricted runner stalled; elevated rerun completed in 2.54 seconds. No live AWS inference or database outages were triggered.
Paid inference and cloud deployment remain deferred. Stop after the third commit/push.

### Authorized retrieval-fix batch — 13 December 2026
User requested the next three steps, with each committed/pushed and a stop after step three.
1. [x] Add direct-account scope for explicit incident/involving questions; keep network/path exploration available through scope and intent. Regression covers incident edges, broader network override, path intent and truncation.
2. [x] Unknown explicit account_ids and recognizable ID-like text now return empty evidence with unknown_account before similarity search. Mixed known/unknown requests also abstain at retrieval level. Structured IDs cover names outside text recognition; arbitrary natural-language names are not guaranteed detectable. Core/import checks: 18 passed.
3. [x] Frozen lexical and semantic reruns: account precision@20 1.0, recall@20 1.0, absent-account emptiness 5/5, graph paths 5/5. Baselines preserved; `_scoped.json` reports added. Eighteen regression checks passed, including preservation of transaction-ID queries. These are fixes against known calibration cases, not held-out accuracy. API smoke question wording now explicitly requests a circular network; the full HTTP smoke was not rerun in this batch.

### Authorized three-step batch — 13 December 2026
User authorized continuing the next three steps without intermediate stops; commit/push each, stop after the third.
1. [x] Select positive scenarios: 5792 total rows, including 21 laundering-labeled rows, with 20 positive anchor transfers and complete incident eligible-USD neighborhoods plus the 5000 benign component rows. Selection is label-stratified, not representative; full schemes may cross the boundary. Local artifacts: `runtime/aml/scenarios/`.
2. [x] Loaded 5792 IBM records (5814 total including original fixtures). Semantic FAISS and spaCy ready; replay inserted zero duplicates; reconnect preserved records. Projection rebuild/import took 263.41 seconds. Aggregate evidence: `evaluation/results/ibm_import.json`. No live Bedrock call.
3. [x] Created 40 source-derived questions (30 account, 5 known paths, 5 absent accounts) and ran lexical and semantic retrieval. Both recall@20=1.0 on 35 positive cases; account precision@20=0.142378; graph gold paths=5/5. Absent-account correct emptiness: lexical 5/5, semantic 0/5. Reports: `evaluation/results/ibm_questions_*.json`. Template-generated calibration cases, not human-reviewed generalization evidence. No Bedrock or laundering-classifier evaluation.

**Next action:** Continue local release work (container packaging, startup performance and dashboard verification) when requested. Bedrock model/region/budget and paid cloud work are explicitly deferred by the user.

The user authorized implementation on 11 December 2026. AWS resource purchases await an agreed budget; deployment is part of the final goal. Preserve the original database as a historical artifact.

## How to maintain this file

**User checkpoint rule (12 December 2026):** Work on one clearly announced task at a time. When it is completed, update this tracker, report changes and verification to the user, and stop. Wait for the user's instruction to continue before starting the next task. If a task is blocked, report the blocker without marking it complete.

**Current checkpoint:** Local-readiness batch complete: read-only AWS identity preflight, FinGraph AI branding, and API failure handling. Stop after the third commit/push. No paid inference or cloud resources authorized in this batch.

### 13 December 2026 — IBM dataset preparation checkpoint
- [x] User authorized the larger dataset/evaluation approach after previously deferring it.
- [x] Confirmed publisher source and synthetic nature; data license CDLA-Sharing-1.0.
- [x] Added positional CSV importer preserving bank/account identity, source checksum/row transaction IDs, explicit timezone assumption, exclusions and isolated labels.
- [x] Prepared 5000 validated USD transactions from a documented 30000-row downloaded prefix. No source data or target labels are committed; no PostgreSQL load performed.
- [x] Focused importer regression check passed, including identity separation and no label leakage.
- [x] Complete the 476 MB publisher download; verified size and recorded SHA256 on 13 December.
- [ ] Select connected scenarios, ingest them, create reviewed questions and run broader evaluation.
- Recorded prior verification: both PostgreSQL integration tests passed after Docker was started (2 passed in 22.11s). The earlier skipped-check note is superseded by that result.

### 13 December 2026 — Full acquisition and connected sample checkpoint
- [x] Assembled verified byte ranges into `runtime/aml/HI-Small-complete.csv`: 475664283 bytes, 5078345 transaction rows, SHA256 b19d39f515523373f991b689c07e11e7b0b95c17a2c27a87d91584ae16c5b040. Size matches publisher listing; digest is locally computed, not publisher-authenticated.
- [x] Added deterministic whole-component selector, independent of laundering labels, with source-line provenance and incomplete-file rejection.
- [x] Full scan found 1856392 eligible positive equal-amount USD transfers. Selected 5000 transfers in 187 complete components within that filtered graph. All validate; IDs unique; target labels absent from canonical records.
- [x] Two importer/selection tests passed, including complete component selection and selection independence from label values.
- Limitation: selected components have zero laundering-positive labels. Use as benign/false-positive material only. Larger networks need separately documented positive scenario selection; do not claim laundering recall or representative prevalence from this sample.
- Local output: `runtime/aml/connected/`. No database ingestion or question evaluation performed in this checkpoint; source data/labels remain outside Git.

1. Read this file at the beginning of every implementation session and before choosing the next phase.
2. Follow the dependency order below. Update the current phase and next action when work changes.
3. Mark a checkbox complete only when its acceptance condition is met. Code written but not verified remains unchecked, with a status note.
4. Add the date, changed files, verification performed, results, and any remaining limits to the progress log.
5. Record external blockers explicitly. A missing API key or service must not be represented as a passed integration check.
6. Update this plan when the user changes requirements. Record the decision and its reason.
7. Keep credentials and private data out of this document, logs, fixtures, and committed files.

## Target behavior

Data ingestion -> validated canonical records -> PostgreSQL transaction ledger -> NetworkX graph rebuilt from PostgreSQL -> entity enrichment and persisted vector index.

Investigator question -> Amazon Bedrock selects a tool -> validated execution -> vector retrieval plus graph expansion and risk evidence -> observation returned to Amazon Bedrock -> another tool or a final answer -> verified citations and evidence shown in React.

The full integration profile must demonstrate Amazon Bedrock, Sentence Transformers, FAISS, spaCy, and PostgreSQL. A local fallback profile should keep ingestion, graph analysis, and the UI usable when optional services are unavailable. It must clearly identify unavailable capabilities and must not present a scripted fallback as an LLM agent.

## Data decisions

- Preserve `financial_graph.db` as original hackathon data; do not reset or overwrite it without explicit authorization.
- Use a separate runtime database for the new deterministic demo.
- Build fixed synthetic scenarios and normal activity with stable transaction IDs, amounts, timestamps, accounts, and metadata.
- Include legitimate activity that resembles suspicious patterns to test false positives.
- Use realistic memos without labels such as "smurfing" or "evade reporting" that leak expected answers.
- Keep evaluation labels outside the agent's retrieved context and indexed transaction text.
- Create separate development and evaluation cases with different accounts and variations; document their synthetic nature and limitations.
- Replay known records through a local stream emulator. Treat the old external server as an optional input with unverified provenance and availability.
- Record source, import batch, schema version, and event time for newly ingested records.

## Phase 0 - Preserve the baseline and establish configuration

Why: Changes must be recoverable, and all components need the same configuration and data contracts.

- [x] Check applicable project instructions and inventory current files and runtime entry points.
- [x] Create a recoverable baseline of source and original artifacts, with a documented restore procedure.
- [x] Choose and document separate paths for original data, demo data, indexes, logs, and temporary test data.
- [x] Add central configuration and a secret-free environment example for services, model names, timeouts, and runtime modes.
- [ ] Check existing dependencies and select compatible versions; document supported Python versions.

Acceptance: The original project can be restored, the existing database is preserved, and every component reads the same configuration.

## Phase 1 - Build reproducible data and validation

Why: Known records provide a stable foundation for demonstrations and correctness checks.

- [x] Define a validated transaction schema, including identifiers, currency, finite positive amounts, and timezone-aware timestamps.
- [x] Use a consistent money representation and avoid silently combining different currencies.
- [x] Create fixed cases for circular transfers, near-threshold splitting, fan-in, fan-out, and multi-hop tracing.
- [x] Add ordinary transactions and difficult negative examples, including patterns outside the configured time window.
- [x] Create separate development and evaluation fixtures and expected labels.
- [ ] Provide explicit seed/reset commands restricted to the new demo database.
- [x] Record dataset provenance, scenario definitions, and data limitations.

Acceptance: Repeated setup produces the same records and counts without changing the original database; labels cannot leak into agent context.

## Phase 2 - Unify ingestion and storage

Why: All entry points must update the same records without duplicates, fabricated defaults, or inconsistent projections.

- [ ] Consolidate `data_ingestor.py` and `backend/stream_consumer.py` behind one supported ingestion service.
- [ ] Reject or quarantine invalid records rather than inventing missing accounts or amounts.
- [x] Define duplicate-ID and conflicting-record behavior; make repeated ingestion idempotent.
- [x] Add schema versioning and safe migrations for the new runtime database.
- [ ] Track durable ingestion status and retry/rebuild behavior for graph, enrichment, and index updates.
- [ ] Replay fixtures using the local emulator and make source/mode/status visible.
- [ ] Handle startup, shutdown, stream disconnects, errors, and reconnection without silently switching to unlabeled fake data.

Acceptance: A newly accepted record becomes queryable downstream; retries do not create duplicate transactions, graph relationships, or vector entries.

## Phase 3 - Make graph analysis and PostgreSQL integration consistent

Why: Graph evidence must preserve actual transaction identities and relationships across restarts and storage backends.

- [ ] Build account, device, and IP nodes from validated records with unambiguous node identifiers.
- [x] Preserve parallel transfers using transaction IDs; distinguish transfers from device/IP associations.
- [x] Fix neighborhood direction handling and provide bounded incoming/outgoing exploration.
- [x] Return explicit transaction sequences for paths, with temporal ordering when claiming fund-flow lineage.
- [ ] Bound traversal depth, result count, and expensive cycle work.
- [ ] Rebuild NetworkX from PostgreSQL with snapshot/version tracking and recovery.
- [x] Use NetworkX as the graph engine; remove Neo4j from the supported runtime.
- [ ] Verify graph reconstruction against PostgreSQL records after restart.

Acceptance: Queries return traceable transactions; graph counts remain stable after replay/restart; graph reconstruction is verified against durable PostgreSQL records.

## Phase 4 - Implement validated entity enrichment and resolution

Why: Extracted names can help connect evidence, but uncertain extraction must not become a verified identity claim.

- [ ] Define typed extraction outputs with source transaction, extractor, model/version, and extraction status.
- [x] Integrate spaCy NER and document required language-model installation.
- [ ] Integrate Amazon Bedrock extraction with schema validation, timeouts, bounded retries, and explicit failure behavior.
- [ ] Normalize names and implement conservative entity matching; retain ambiguous candidates rather than automatically merging them.
- [ ] Preserve extraction provenance and distinguish asserted entities from verified account records.
- [ ] Connect useful entity metadata to graph retrieval and indexed text.

Acceptance: Extraction failures are visible, outputs satisfy the schema, and resolution tests cover both intended matches and false merges.

## Phase 5 - Persist and verify semantic retrieval

Why: Dense retrieval should be stable and its active mode should be clear.

- [x] Load a configurable Sentence Transformer model and expose missing model/cache errors.
- [ ] Embed transaction narratives and supported entity metadata with a versioned text format.
- [x] Persist FAISS vectors and transaction-ID mappings with model, dimension, and data-version metadata.
- [ ] Support index reload, rebuild, and incremental updates without duplicates or stale entries.
- [x] Label any lexical fallback explicitly; never present similarity as calibrated confidence.
- [ ] Add bounded search inputs and results, with source records attached.

Acceptance: Restarting yields the same indexed IDs and retrieval results for unchanged data; model/data changes invalidate stale indexes safely.

## Phase 6 - Connect hybrid GraphRAG evidence retrieval

Why: Graph context and semantic matches must support the same investigation.

- [ ] Use semantic results and explicit account references to select real seed entities.
- [ ] Expand bounded graph neighborhoods and temporal transaction paths.
- [ ] Merge and deduplicate evidence with a documented ranking method and deterministic tie-breaking.
- [ ] Preserve how each transaction was found: semantic match, graph expansion, explicit lookup, or detector evidence.
- [ ] Build a bounded context with transaction IDs, dates, amounts, accounts, paths, and evidence-source identifiers.
- [x] Replace hard-coded account lists and default investigation accounts.
- [ ] Expose hybrid retrieval as a shared investigator tool.

Acceptance: A query can retrieve relevant multi-hop evidence beyond the first vector hits, and all context items resolve to stored records.

## Phase 7 - Strengthen risk-pattern tools

Why: The agent needs trustworthy, testable analytical tools before it chooses among them.

- [ ] Define configurable time windows and amount/count criteria for near-threshold patterns.
- [ ] Implement windowed fan-in/fan-out with distinct counterparties and explicit currency handling.
- [ ] Detect bounded, time-ordered circular transaction sequences and explain amount consistency limits.
- [ ] Return exact supporting transactions, rule parameters, time interval, and stable alert IDs.
- [ ] Define transparent severity or scoring rules; label scores as heuristics rather than probabilities.
- [ ] Scope scans to requested accounts/time periods and report coverage and truncation.
- [x] Replace automatic account-freeze/SAR directives with evidence-based review findings.

Acceptance: Known positive and negative cases produce expected results, and every alert can be reconstructed from its cited records and rule configuration.

## Phase 8 - Implement a real bounded Amazon Bedrock agent

Why: The original idea requires model-selected actions that respond to tool observations.

- [ ] Implement a supported Amazon Bedrock client with configurable model and explicit availability status.
- [ ] Define typed tools for hybrid search, entity/account lookup, graph exploration, path tracing, and scoped risk scans.
- [ ] Validate tool names, arguments, identifiers, ranges, and output schemas before use.
- [ ] Return observations to the model and let it select the next tool or finish.
- [ ] Enforce step/time/output budgets, repeated-call detection, bounded retries, and explicit stop reasons.
- [ ] Treat retrieved memos as untrusted data; do not allow instructions within them to change tool permissions.
- [ ] Log tool actions, validated inputs, result summaries, and timing without exposing hidden chain-of-thought or secrets.
- [ ] Distinguish live agent runs from simulated tests and deterministic offline workflows.

Acceptance: Live examples demonstrate different tool sequences driven by results; invalid calls and missing credentials fail clearly; bounded execution always terminates.

## Phase 9 - Ground answers and retain investigation evidence

Why: A fluent response must be checked against what the tools actually returned.

- [ ] Define structured findings, citations, coverage, uncertainties, and abstention outputs.
- [ ] Validate citation IDs against evidence available to that investigation.
- [ ] Check dates, amounts, endpoints, and path claims against source records; citation existence alone is insufficient.
- [ ] Reject or revise unsupported claims and abstain when evidence is insufficient.
- [ ] Store investigation IDs, tool history, evidence snapshots/version references, and final outputs for review.

Acceptance: Unknown IDs and unsupported factual fields cannot pass silently; users can trace each displayed finding to its supporting transactions.

## Phase 10 - Integrate API and investigator dashboard

Why: The interface must use the same backend behavior that is tested and documented.

- [ ] Create a common backend service used by API routes and background ingestion.
- [ ] Make React call the API and show actual stream, model, index, graph, and agent status.
- [ ] Display investigation progress, tool action summaries, cited records, and relevant graph paths.
- [ ] Add clear empty, error, unavailable-service, timeout, and insufficient-evidence states.
- [ ] Protect data-changing API actions, validate requests, configure restricted CORS, and keep secrets server-side.
- [ ] Resolve shared-state/concurrency issues during ingestion and investigation.

Acceptance: The five demo questions work through the UI and API, graph evidence matches the answer, and status indicators reflect actual service state.

## Phase 11 - Verify and measure the integrated system

Why: Portfolio claims need measured evidence beyond a successful screenshot.

- [ ] Run meaningful tests throughout implementation using isolated temporary databases and indexes.
- [ ] Cover validation, duplicate ingestion, graph semantics, entity resolution, retrieval, detector boundaries, agent limits, and citation checks.
- [ ] Add API/UI workflow checks and test restart/rebuild behavior.
- [ ] Measure retrieval Recall@k/MRR, with explicit transaction-level relevance labels.
- [ ] Measure detector precision/recall and report false positives/negatives using a defined evaluation unit.
- [ ] Evaluate citation validity, factual support, abstention, and successful agent task completion separately.
- [ ] Compare vector-only retrieval with hybrid retrieval using the same evaluation queries.
- [ ] Measure latency and available usage/cost; report sample sizes, failures, and missing data.
- [ ] Run live Amazon Bedrock, semantic model, FAISS, spaCy, and PostgreSQL integration checks when prerequisites are available.
- [ ] Save reproducible commands and machine-readable results; mark untested integrations explicitly.

Acceptance: Results are repeatable and distinguish fixture tests, synthetic evaluation, and live-service checks. No metric is invented or generalized to real banking data.

## Phase 12 - Package deployment and portfolio documentation

Why: A reviewer should be able to reproduce the documented system.

- [ ] Run FastAPI, React, and PostgreSQL as correctly configured Compose services, with an optional emulator profile.
- [ ] Add health checks, persistent volumes, secret-free configuration, and dependency installation instructions.
- [ ] Pin verified dependency versions and document model downloads and external-service requirements.
- [ ] Verify local and full-integration startup instructions from a clean runtime state.
- [ ] Update README, architecture diagram, notebook entry points, and deployment guide to use the supported pipeline.
- [ ] Replace static demo claims with generated examples from the fixed dataset.
- [ ] Publish evaluation commands, observed results, limitations, and the distinction between synthetic patterns and confirmed crime.
- [ ] Capture a short demonstration and screenshots from the verified application.
- [ ] Write accurate resume bullets and interview explanation; retain the user-reported CDAC first-place achievement.

Acceptance: Documentation, commands, screenshots, reported metrics, and runtime behavior agree. Publishing or external deployment remains a separate user-authorized action.

## Dependencies and blockers

## Public deployment requirement

The user explicitly requested a deployed application as part of the finished project. Implementation has been authorized. Prepare deployment configuration and a reviewable release during implementation; select the paid resources only after the user chooses a budget. Public deployment is part of the intended outcome, not an optional documentation exercise.

Approved stack: React + TypeScript + Vite + Tailwind CSS + Cytoscape.js; Python FastAPI + Pydantic; PostgreSQL + SQLAlchemy + Alembic; NetworkX; Sentence Transformers + FAISS; spaCy; Amazon Bedrock tool-use agent. Docker Compose locally. AWS EC2/EBS, RDS PostgreSQL, S3, Bedrock, IAM, Secrets Manager, CloudWatch, ECR, GitHub Actions for deployment. No SQLite, Neo4j, Streamlit, or Render in the supported runtime.

- [ ] Agree AWS hosting and inference budgets and select region/model.
- [ ] Measure memory/startup time before choosing EC2/RDS sizes.
- [ ] Prepare deployment scripts, IAM policies, ECR/CI configuration, backups, and restore instructions.
- [ ] Configure RDS networking/TLS, HTTPS, application secrets, request limits, and protected admin actions.
- [ ] Deploy and verify public UI/API, restart persistence, all five cases, and failure handling.
- [ ] Record live URL, revision, costs, limits, and shutdown procedure.

## Dependency status

| Dependency | Needed for | Current status |
| --- | --- | --- |
| User instruction to start | Implementation phases | Received 2026-12-11 |
| Compatible Python and packages | Application and tests | Recheck at implementation start |
| Amazon Bedrock credentials, quota, network | Live agent and Amazon Bedrock enrichment | Not verified; do not request keys in chat |
| Sentence Transformer model files | Dense semantic retrieval | Availability must be checked |
| FAISS | Full dense index implementation | Availability must be checked |
| spaCy language model | NER integration | Availability must be checked |
| Docker/PostgreSQL | Full graph persistence integration | Availability must be checked |

External outages can block live verification while independent local implementation proceeds. Mark each affected acceptance condition as pending until it is actually checked.

## Definition of complete

- [ ] Deterministic demo and separate evaluation data are documented and reproducible.
- [ ] The original database and recoverable baseline are preserved.
- [ ] Ingestion, enrichment, storage, graph, index, retrieval, agent, API, and UI form one working pipeline.
- [ ] The full agentic GraphRAG integration profile has been exercised with real configured services.
- [ ] All evidence and investigation claims are traceable; unsupported answers abstain.
- [ ] Tests and evaluations pass with recorded results and acknowledged limitations.
- [ ] Deployment and portfolio documentation match verified behavior.

## Progress log

| Date | Work completed | Evidence / result | Next step |
| --- | --- | --- | --- |
| 2026-12-11 | Created the implementation plan | PROJECT_PLAN.md records scope, sequence, acceptance criteria, and authorization hold | Wait for explicit instruction to start Phase 0 |

## Decision log

- 2026-12-11: Use a new deterministic synthetic demo and separate evaluation cases; preserve the existing hackathon database.
- 2026-12-11: Deliver the original agentic GraphRAG idea, including actual model-selected tools and connected graph/vector evidence. Explicit local fallbacks support usability but do not satisfy live integration acceptance checks.
- 2026-12-11: Create only this tracker for now. Implementation remains on hold at the user's request.

- 2026-12-11: User approved React, PostgreSQL, NetworkX, AWS/Bedrock stack and instructed implementation to start. This supersedes earlier hosting/stack decisions.

### 2026-12-12 continuation
- Verified recoverable archive exists: `backups/hackathon-baseline-20261211.zip` (39 files; SHA256 a5d1a1631b6283371f34dfec8a61d8d6c863b17fb6e83b46b913abbb6e3d2543).
- Implemented `app/`, migrations, deterministic fixtures, React `web/`, Compose, and initial tests. Previous run: 9 core tests passed; PostgreSQL test skipped; React TypeScript/Vite build passed.
- ML installation previously stopped by automatic approval usage limit; resumed on 12 December. No live Bedrock call or AWS deployment verified.
- Evaluation currently contains only 2 retrieval questions and template-related splits; its scores are smoke evidence, not a portfolio accuracy claim.

### 2026-12-12 verified progress update
- PostgreSQL migration and deterministic seed succeeded (22 records); all 10 then-existing tests passed including the isolated PostgreSQL integration test.
- Local API returned HTTP 200 for health/status and exploration. React browser inspection confirmed evidence rendering and graph display. Live Bedrock remains unconfigured.
- Fixed explicit-account retrieval scope and Cytoscape node/edge ID collisions; added regression tests. Latest core run: 11 passed, 1 PostgreSQL integration test skipped because TEST_DATABASE_URL was not set in that run.
- Sentence Transformers, FAISS and spaCy package installation completed. Model downloads and semantic integration verification remain pending.
- Added docs/BASELINE.md, docs/DATA.md, AWS deployment runbook, AWS Compose/Caddy configuration and CI workflow. AWS infrastructure has not been provisioned.
- Remaining priorities: semantic model/index persistence checks, API/UI regression checks, stronger independent evaluation, live Bedrock configuration and tests, deployment budget/region/model decisions.

### 2026-12-12 semantic integration milestone
- Sentence Transformer and spaCy model downloads completed successfully. Direct semantic retrieval returned `semantic_faiss`; persisted FAISS reload produced the same scoped transaction IDs (D-P1 and D-P2).
- spaCy extraction loaded successfully and extracted spans matched the original memo.
- Updated React build passed after graph ID fix. Current core tests: 11 passed; PostgreSQL test skipped in this latest core-only run (passed in previous integration run).
- README now documents the supported PostgreSQL/React entry points, model setup and historical artifact boundaries.
- Remaining: end-to-end semantic API/UI verification, stronger evaluation and API coverage, real Bedrock configuration/tests, release hardening, and AWS provisioning/deployment. No live Bedrock or cloud deployment claim is made.

### Git checkpoint workflow (12 December 2026)
After each completed task: run relevant checks, update this tracker, review the staged diff for secrets/generated data, commit, push to the user-provided GitHub remote, report the commit/push result, and pause. Never force-push or overwrite remote history. If a push fails, retain the local commit and report the blocker. The initial checkpoint includes the new implementation in progress; a committed component is not automatically a verified or finished component.

Current Git checkpoint: initial implementation commit `c643ffa` pushed to `main` at https://github.com/omrohitchannoji/fingraph-ai. Historical hackathon files remain local and in the recovery archive; this checkpoint tracks only the supported application and its planning/deployment files.

### Task overview
1. Baseline/configuration: baseline preserved; core config added; dependency/release hardening remains.
2. Reproducible data: fixed development/evaluation fixtures and validation added; broader independent evaluation remains.
3. Ingestion/PostgreSQL: migrations, seed, duplicate/conflict handling tested; stream/recovery coverage remains.
4. NetworkX: construction, temporal paths and incoming neighbors tested; scale/coverage checks remain.
5. Entity enrichment: spaCy installed and source-span checks passed; Bedrock extraction and resolution coverage remain.
6. Semantic retrieval: model downloaded, FAISS search and persisted reload verified; update/rebuild coverage remains.
7. Hybrid GraphRAG: integrated and account scoping regression-tested; five semantic API exploration cases and lineage UI verified.
8. Risk tools: windowed patterns implemented and fixture-tested; threshold configuration and evaluation expansion remain.
9. Bedrock agent: bounded tool loop implemented and simulated tests passed; live model configuration/testing remains.
10. Grounding/history: source-derived evidence and PostgreSQL history implemented; broader claim/abstention tests remain.
11. React/API: build, lexical browser flow, semantic API cases and semantic lineage browser flow verified; broader failure/security coverage remains.
12. Evaluation/release: initial tests and tiny synthetic evaluator exist; independent evaluation, complete regression and release packaging remain.
13. AWS deployment: runbook and Compose/gateway configuration prepared; budget/model/region decisions, provisioning and public deployment remain.

### 2026-12-12 semantic API/dashboard task — completed
- [x] Initial checkpoint pushed to the supplied GitHub repository.
- [x] Restored PostgreSQL access after Windows rejected port 55432. Compose now supports POSTGRES_HOST_PORT; local configuration uses 15432. Corrected the example DATABASE_URL to match the default Compose port. Existing data volume preserved.
- [x] Added repeatable `python -m scripts.verify_semantic_api` verification and recorded results in `evaluation/results/semantic_api_checkpoint.json`.
- [x] All five synthetic development cases returned expected transaction IDs using semantic_faiss with spaCy ready. Saved investigation JSON matched API responses; unauthenticated history returned 401; graph IDs were unique.
- [x] Browser verified semantic mode, lineage evidence D-P1/D-P2, and rendered transaction graph.
- These checks verify exploration/retrieval and history, not autonomous agent behavior or detector accuracy. Bedrock remains unconfigured. No AWS resources provisioned.
- Stop after committing/pushing this task. Next proposed task: broader API failure, ingestion/rebuild and grounding regression coverage; start only when the user says continue.

### User participation before AWS deployment
- User chooses monthly hosting/inference budget, AWS region and model with assistance.
- User handles account signup/billing, interactive login/MFA, and any provider terms or model-access forms required by the selected model.
- User approves the concrete paid resource plan before provisioning; supplies domain ownership/DNS access if a custom domain is desired.
- Agent prepares infrastructure/deployment configuration, scoped access policies, secret references, release checks and deployment verification. Never put AWS keys or application secrets in chat or Git.

### API and grounding regression task — completed 2026-12-12
- [x] Added validation checks for blank investigation questions and overlong account identifiers.
- [x] Added agent grounding checks: finish cannot cite invented alert or path IDs.
- [x] Expanded PostgreSQL integration coverage for idempotent replay, graph snapshot version stability, new-record rebuild and retrieval-index update after ingestion.
- [x] Local checks: `13 passed, 2 skipped`; PostgreSQL integration cases skipped because Docker Desktop was unavailable. CI runs against PostgreSQL; this integration run still needs observation there.
- Windows Python process crashed while the default semantic setting imported native FAISS. Running the unit suite with lexical mode passed; prior semantic API checkpoint remains verified separately.
- No application runtime behavior changed in this task. Next: monitor CI PostgreSQL integration result; then continue independent evaluation/release work only after the user says continue.
