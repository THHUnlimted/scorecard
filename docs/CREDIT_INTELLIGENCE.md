# Scorecard — Credit Building Intelligence

> Source: Technical Specification v1.0, February 2026
> Scope: Score simulation, personalized paths, progress tracking, path recalculation, credit diagnostics
> Last updated: 2026-03-06 (Step 4g — Phase 4 complete, outcome enrichment documented)

---

## Existing Infrastructure (from Phase 2)

Phase 3 builds on these established patterns — extend, do not rebuild:

- **AI abstraction layer:** `CreditAIService` ABC with `calculate_paths()` and `simulate_score_impact()` stubs. `ClaudeDisputeService` pattern (tool_use for structured output, Pydantic validation, retry-with-context on failure, token usage logging) is the template for new implementations.
- **Compliance validator:** `CROAComplianceValidator` with YAML phrase lists. Must be extended to cover path recommendations and score predictions (see COMPLIANCE.md).
- **Credit Builder timeline:** React component with filled/progress/empty dots, expandable cards, pulsing live indicator. Reuse for path progress tracking UI.
- **Test infrastructure:** Dockerfile.test (Python 3.12), Docker Postgres integration tests with savepoint-per-test isolation, `scorecard_app` role for RLS tests.
- **RLS + encryption patterns:** All conventions established. New tables follow existing patterns.
- **Celery Beat:** Already running for FCRA timers. Add path recalculation scheduled tasks.

---

## 1. Score Simulation & Prediction

### Architecture

Takes user's current credit profile + proposed action (pay down balance, open account, close account, dispute item, become authorized user) → returns estimated score range per relevant scoring model. **Output is always a range, never a single number.**

### Guidelines

- **Range-based outputs only.** Never predict a specific score. Always a range (e.g., +15 to +25 points). More honest (models are opaque) and defensible under CROA (prohibits guaranteeing specific outcomes).
- **Multi-model awareness.** Paying down a credit card improves FICO 8, FICO Auto 8, and FICO Bankcard 8 by different amounts (utilization weighted differently). Return per-model estimates aligned with the scoring models in each UI tab.
- **Confidence indicators.** Every prediction has a confidence level. Utilization changes = high confidence. Opening a new account = lower confidence (depends on interaction with age, mix, inquiries).
- **Fallback heuristics.** Demo phase: rule-based simulator using known FICO factor relationships (utilization curves, inquiry decay, account age thresholds). Production: validated trained model. Abstraction layer makes the swap transparent.
- **Disclaimer integration.** Every simulation result must include a visible disclaimer. Make it a required field in the response schema so it cannot be omitted in any UI rendering.
- **Compliance requirement:** Every simulation output passes through the compliance validator before reaching the user. "Will increase" → blocked. "May increase by an estimated 15–25 points" → allowed.

### Recommended Tools

| Tool | Action | Purpose |
|---|---|---|
| SHAP | KEEP | Explainability — shows which factors contributed most |
| scikit-learn | KEEP (later) | For regression on score deltas when graduating from rules to trained model |
| LightGBM/XGBoost | ADD | Nonlinear feature interactions (utilization × age × inquiries) |
| FICO factor research | ADD | Rule-based foundation for demo phase |
| ~~scorecardpy~~ | DROP | Lender credit risk scoring — completely different problem |
| ~~OptBinning~~ | DROP | Lender risk model binning — wrong framing |

### Implementation Notes (Step 3b)

**Score Simulation Engine** (`app/services/score_simulation.py`, ~500 lines):
- Pure-function engine with no DB/API dependencies — trivially testable
- `CreditProfile`, `AccountSnapshot`, `ScoreSnapshot`, `ModelScoreRange`, `SimulationOutput` dataclasses
- `SCORING_MODEL_WEIGHTS` — distinct weight dicts for all 8 models (FICO 8/Auto 8/Bankcard 8/2/4/5/Vantage 3/4) with source citations
- `UTILIZATION_BANDS` — 5-band non-linear curve (optimal ≤9%, good 10-29%, fair 30-49%, poor 50-74%, severe 75%+)
- 6 action handlers: `pay_down_balance`, `open_account`, `close_account`, `dispute_item`, `become_authorized_user`, `request_credit_limit_increase`
- Confidence levels: high (utilization changes), medium (account mix), low (dispute outcomes)

**AI Explanation Service** (`app/services/ai/claude_credit.py`):
- `ClaudeCreditService.explain_simulation()` — Claude tool_use with `submit_explanation` tool schema
- Prompt template: `app/ai/prompts/simulation/v1/explain_impact.txt`
- Retry with corrective context on schema failure
- Graceful degradation: returns `None` on failure — simulation still returns computed numbers without explanation
- Token usage and cost logging per request

**Simulation Router** (`app/routers/simulation.py`):
- `POST /api/v1/simulation/estimate` — assembles CreditProfile from DB → runs engine → calls Claude for explanation → validates compliance → persists → gates on compliance
- `GET /api/v1/simulation/history` — returns user's simulation history
- Compliance gating: failed compliance → HTTP 422, record stored for audit but explanation not returned

**Test coverage:** ~50 simulation engine tests + 8 endpoint tests + 14 compliance tests. All action types, multi-model divergence, edge cases covered.

---

## 2. Personalized Credit Building Paths

### Architecture: AI Generates, Code Executes

AI receives: full credit profile, stated goals (mortgage readiness, general improvement, specific card approval), constraints (available cash, willingness to open accounts). Returns three structured path objects, each with ordered steps.

### Three Path Types

| Path | Strategy | Character |
|---|---|---|
| **Recommended** | Balanced risk and timeline | Conservative, steady improvement |
| **Faster** | More aggressive, higher effort | Combines multiple tactics simultaneously |
| **Risky** | Maximum speed, accepts tradeoffs | Short-term score dips for long-term gains |

Paths must represent **genuinely different strategies**, not just different speeds.

### Path Generation Guidelines

- **Step granularity.** Not "reduce credit utilization" but "pay $1,200 on your Visa ending in 4582 before your February 15 statement close date to bring utilization from 35% to 25%." Specific numbers, dates, accounts.
- **Dependency chains.** Steps have prerequisites. "Request credit limit increase on Mastercard" must not appear until "Make 6 consecutive on-time payments on Mastercard" is complete. AI encodes dependencies; sequencing engine enforces them.
- **Timeline estimation.** Each step includes estimated duration and completion date. Paying a balance = immediate. Dispute resolution = 30-45 days. Building payment history = months. Aggregate for full path timeline.
- **Projected outcomes per step.** Each step has an estimated score impact range. Users see what to do, why it matters, and how much it contributes.
- **Financial constraint respect.** If user has $500 available, never suggest a $3,000 paydown.
- **Multi-model optimization.** Mortgage readiness paths optimize for FICO 2, 4, and 5 (legacy mortgage scores), not just FICO 8. An action helping FICO 8 might be neutral or harmful under legacy models.
- **Transparent tradeoffs.** Each path explicitly states what it trades off. Faster path: "Includes a hard inquiry that temporarily lowers score by 5-10 points but is offset within 60 days by utilization improvement."
- **Compliance requirement:** Every path description, step description, and projected outcome passes through the compliance validator. No guarantee language anywhere in path output.

### Recommended Tools

| Tool | Action | Purpose |
|---|---|---|
| json-rules-engine | KEEP (ref) | Pattern reference for rules-as-data structure |
| durable-rules | ADD | Lightweight Python rule engine for FastAPI |
| Pydantic + YAML rules | ADD | Rules as versioned config with pytest coverage |
| ~~OPA~~ | DROP | Requires Rego language + separate server, designed for K8s admission control |
| ~~Cerbos~~ | DROP | Authorization engine, wrong tool category |
| ~~OpenFisca~~ | DROP | Heavy rules-as-code framework, overkill for initial rule count |

### Implementation Notes (Step 3c)

**Data Models** (`app/models/path.py`):
- `CreditPath` — AI-generated path with strategy (recommended/faster/risky), goal_type (mortgage_readiness/general_improvement/card_approval), estimated timeline/score impact, tradeoffs, financial_constraints (JSONB), compliance_status, AI model/cost tracking, generation_group_id. `__versioned__`, `UserOwnedMixin`.
- `PathStep` — individual step within a path. step_order, title, description, action_type, action_params (JSONB), estimated_duration/score impact, depends_on (JSONB list of step IDs), status (pending/in_progress/completed/skipped/failed), verification_type (self_reported/score_check/account_update/document_upload), completed_at. `__versioned__`, `UserOwnedMixin`.
- 5 enums: `GoalType`, `PathStrategy`, `PathStatus`, `StepStatus`, `VerificationType`
- Migration 0007: 2 tables + RLS + GRANT + 2 version tables. Single Alembic head.

**Path Service** (`app/services/path_service.py`):
- `validate_step_dependencies(steps)` — Kahn's algorithm for topological sort / cycle detection. Catches cycles, self-references, unknown step references.
- `validate_financial_constraints(steps, constraints)` — ensures no step suggests spending more than available_cash.
- `validate_step_order(steps)` — verifies step_order values are contiguous from 1.

**AI Path Generation** (`app/services/ai/claude_credit.py`):
- `ClaudeCreditService.calculate_paths()` — Claude tool_use with `submit_credit_paths` tool schema
- Tool schema enforces 3-path array, each with ordered steps using `depends_on_step_orders` (integer references, not UUIDs)
- Prompt template: `app/ai/prompts/paths/v1/generate_paths.txt`
- max_tokens=4096, retry with corrective context, graceful degradation (returns None on failure → 503)

**Paths Router** (`app/routers/paths.py`, 5 endpoints):
- `POST /generate` — assembles credit profile → calls Claude → validates compliance on all text → validates DAG + financial constraints + step order → translates depends_on_step_orders to step IDs → persists 3 CreditPath + all PathStep records → returns PathGenerateResponse
- `GET /` — list user's paths with optional status/goal_type filters
- `GET /{id}` — get path with all steps
- `GET /{id}/steps` — list steps for a path
- `PATCH /{id}/steps/{stepId}` — update step status with transition validation (pending→in_progress→completed/skipped/failed) and dependency completion check

**Compliance:** `ContentType.PATH_RECOMMENDATION` added — applies simulation_language + guarantee_language rule sets. All path/step text fields validated before storage.

**Test coverage:** 13 model tests + 16 service tests + 14 endpoint tests + 7 AI tests + 6 compliance tests + 4 RLS integration tests = 60 new tests.

---

## 3. Path Progress Tracking & Step Sequencing

### UI Pattern

Use the **same expandable card + vertical timeline pattern** from Credit Builder. Filled/progress/empty dot system, pulsing live indicator, step-by-step layout. Extend this pattern, do not invent a new one.

**Note:** The Credit Builder timeline component was built in Phase 2 (`src/components/disputes/dispute-timeline.tsx`). Phase 3 should extract the shared timeline primitives (dots, connectors, expandable cards) into reusable components, then build path-specific variants alongside the existing dispute timeline.

### Guidelines

- **Step verification.** Auto-verify where possible (balance decreased, payment posted, new account appeared). Prompt manual confirmation where not (sent goodwill letter, called creditor).
- **Branching logic.** If a step fails (dispute denied, CLI rejected), present branching options pre-computed by AI during path generation as contingency plans. "Escalate to CFPB" or "Gather additional evidence and refile."
- **Progress persistence.** Step completion stored durably. Switching paths carries over progress on common completed steps. Requires step-level identity, not just path-level.
- **Milestone celebrations.** Acknowledge significant completions. Show score impact. Keep tasteful and informative, not gamified badges.

### Implementation Notes (Step 3d)

**Step State Machine** (`app/services/step_workflow.py`):
- `StepWorkflowService` — follows same pattern as dispute workflow (`app/services/workflow.py`)
- 7 states: locked, available, pending, in_progress, completed, failed, skipped
- 6 transitions: unlock (locked→available), start (available→in_progress), complete (in_progress→completed), fail (in_progress→failed), skip (available→skipped, locked→skipped)
- `unlock` is system-only — users cannot call it directly (enforced at service layer)
- Each transition creates an append-only `PathStepTransition` audit record
- Hook registry for transition side effects (same pattern as dispute `_transition_hooks`)

**Dependency Resolution** (`update_step_availability()`):
- After any step completion/skip, scans all locked steps in the same path
- For each locked step: checks if ALL depends_on UUIDs are completed or skipped
- If all deps satisfied → automatically applies `unlock` trigger (system actor)
- O(n) single-pass algorithm — no recursive walks

**Failure Branching + Contingency**:
- On step failure: reads `step.action_params.contingency` (JSONB array) if present
- Returns contingency options in the fail response for user selection
- `POST .../contingency` endpoint inserts new adjusted step, revalidates DAG

**Cross-Path Progress Carry-Over** (`carry_over_progress()`):
- Called when a path is activated
- Finds matching completed steps across user's other paths by identity tuple: (action_type, action_params)
- Marks matching steps as completed (system actor), runs dependency resolution

**Auto-Verification** (`app/tasks/step_verification.py`):
- Celery Beat task running every 6 hours
- Checks in_progress steps with `score_check` or `account_update` verification types
- Compares current user data against step action_params criteria
- Auto-completes steps when verification passes (system actor)

**New Endpoints** (5, in `app/routers/paths.py`):
- `POST /paths/{id}/steps/{stepId}/start` — available → in_progress
- `POST /paths/{id}/steps/{stepId}/complete` — in_progress → completed (with optional verification_notes)
- `POST /paths/{id}/steps/{stepId}/fail` — in_progress → failed (returns contingency options)
- `GET /paths/{id}/progress` — path progress summary (counts + percent_complete)
- `POST /paths/{id}/steps/{stepId}/contingency` — apply chosen contingency option

**Centralized RLS** (`app/dependencies.py`):
- `get_authed_db()` dependency combines `get_current_user_id()` + `get_db()` + `set_rls_user()` into one
- All 8 routers refactored to use it — zero manual `set_rls_user()` calls in routers

**AI Cost Tracking** (`AIGenerationResult` dataclass):
- `calculate_paths()` and `explain_simulation()` now return `AIGenerationResult` with data, cost_estimate, input_tokens, output_tokens
- Cost stored on CreditPath and ScoreSimulation records

**Test coverage:** 26 new tests (13 step workflow unit + 13 step endpoint tests). Total: 531 pass + 1 xfail.

### Recommended Tools

| Tool | Action | Purpose |
|---|---|---|
| XState | KEEP | Visualizing step sequences and unlock conditions |
| Celery Beat | ADD | Scheduled progress checks, reminder triggers, streak calculations |
| Task dependency patterns | ADD | Study Linear/Todoist for blocking relationships and completion evidence |
| ~~Habitica~~ | DROP | Full RPG app, too large and domain-specific |
| ~~Temporal~~ | DROP | Still overkill at 10K users |

---

## 4. Path Recalculation on New Data

### Material Change Thresholds

Not every data change warrants recalculation. Only these trigger it:
- Score change of **10+ points**
- Utilization change of **5+ percentage points**
- New account or inquiry appearing
- Dispute state transition to resolved

### Guidelines

- **Diff-based communication.** Show user what changed and why. Never silently reorder steps. Example: "Your Equifax score increased by 15 points. Step 3 (request CLI) moved earlier because approval odds improved."
- **Preserve user investment.** Completed steps stay completed. Recalculation adjusts remaining steps only.
- **Async processing.** Background job via Celery, not synchronous API call. Push notification on completion, update UI on next load or via websocket.
- **Frequency cap.** Max one recalculation per 24 hours per user. Aggregate multiple changes within the window.

### Recommended Tools

| Tool | Action | Purpose |
|---|---|---|
| Celery | ADD | Already in stack — trigger via DB signals or webhook events |
| Prefect | KEEP (ref) | Pattern reference for idempotent, retryable computation |
| ~~Temporal~~ | DROP | Third appearance, same verdict |

### Implementation Notes (Step 3e)

**Data Model** (`app/models/path.py`):
- `TriggerType` enum: `score_change`, `utilization_change`, `new_account`, `dispute_resolved`, `manual`
- `RecalculationStatus` enum: `pending`, `completed`, `skipped`, `failed`
- `PathRecalculation` model: tracks trigger, old/new path IDs, diff summary, status, error message
- `PathStatus.SUPERSEDED` added — distinguishes system-replaced paths from user-abandoned
- `User.last_recalculation_at` — 24hr cap enforcement
- Migration `0009`: `path_recalculations` table with RLS, indexes on `(user_id, created_at)` and `(user_id, status)`

**Service Extraction** (`app/services/path_generation.py`):
- `generate_paths_for_user()` extracted from `paths.py` router — callable from both HTTP and Celery
- `PathGenerationResult` dataclass (paths + generation_group_id)
- `PathGenerationError` replaces `HTTPException` — router translates to appropriate HTTP status
- Router is now a thin wrapper: validates goal_type, calls service, catches errors

**Change Detection** (`app/services/recalculation.py`):
- `detect_score_change(old, new, threshold=10)` — absolute delta comparison
- `detect_utilization_change(old_bal, old_lim, new_bal, new_lim, threshold_pp=5.0)` — percentage point delta
- `compute_path_diff(old_steps, new_steps)` — identity matching by `(action_type, account_reference, target_criteria)`, same tuple as `carry_over_progress()`
- `get_user_active_path()` — latest active path by created_at desc
- `check_recalculation_cap()` — True if blocked (within 24h OR pending recalculation exists)

**Celery Task** (`app/tasks/path_recalculation.py`):
- `recalculate_path_task`: bind=True, max_retries=3, default_retry_delay=60
- Flow: cap check → find active path → generate new paths → compute diff → carry over → supersede old → update timestamp
- 4 dispute resolution hooks via `register_transition_hook()`: response_received/under_review → resolved_success/resolved_denied

**Trigger Wiring** (routers):
- `scores.py` POST /scores: after commit, find previous score for same bureau/model, detect 10pt+ change
- `accounts.py` PUT /{id}: snapshot old balance/limit before update, detect 5pp+ utilization change after commit
- `accounts.py` POST /: new account with active path dispatches task
- All triggers are wrapped in try/except to avoid disrupting the primary endpoint

**API Endpoints** (3 new, 42 total):
- `GET /api/v1/paths/recalculations` — list with trigger_type/status filters
- `GET /api/v1/paths/recalculations/{id}` — detail, 404 if not found
- `POST /api/v1/paths/recalculate` — manual trigger, 202 Accepted, validates active path (422) and 24hr cap (429)
- Route ordering: recalculation endpoints registered before `/{path_id}` to prevent "recalculations" matching as path_id

**Test coverage:** 76 new tests (8 path generation service + 37 recalculation service + 31 endpoint/trigger/task). Total: 607 pass + 1 xfail.

### Step 3g Implementation Notes (Test Hardening)

**Phase 3 completion summary:**
- Auto-verification Celery task (`step_verification.py`) now has 19 unit tests covering `_check_score_criteria`, `_check_account_criteria`, and full task execution
- Cross-path carry-over has 4 unit tests verifying identity tuple matching: `(action_type, action_params.account_reference, action_params.target_criteria)`
- Path superseding: when recalculation completes, old path status → `SUPERSEDED`, new path status → `active`
- RLS verified on path_step_transitions and path_recalculations tables (4 integration tests)
- Full user journey test: profile → score → path generation → step start → step complete → dependency cascade unlock
- Score change → recalculation E2E test: 15pt change → task dispatched → old path superseded → new path active → diff_summary stored

**Auto-verification task behavior:**
- Runs every 6h via Celery Beat
- Queries all `PathStep` with `status=in_progress` and `verification_type` in (score_check, account_update)
- For `score_check`: compares user's latest score against `action_params.target_score`
- For `account_update`: checks balance ≤ target_balance AND payment_status matches target_payment_status
- Errors on individual steps are caught and logged, processing continues to next step
- Returns `{"checked": N, "completed": M}`

**Final test counts (Phase 3):** 635 backend unit + 1 xfail, 38 integration, 74 frontend = **747 total**

---

## 5. Credit Diagnostic Service (Phase 4)

### Purpose

CreditDiagnosticService is the analytical layer that ties together simulation, paths, and recalculation. It takes a user's full credit profile and produces a structured factor breakdown aligned to the 5 FICO scoring categories — telling the user *what* is dragging their score down, *by how much*, and *what to do about it*.

This transforms the Score Builder page from a card approval gauge (monetization feature) into the front door of the credit improvement journey (product feature).

### Architecture

**Input:** User's full profile — accounts, scores, payment history, inquiries, existing disputes.

**Output:** Structured `DiagnosticReport` with 5 factor assessments:

| Factor | Weight | What It Analyzes |
|---|---|---|
| **Payment History** | 35% | Late payments, collections, public records. Identifies specific negatives: "90-day late on Discover from Oct 2023 is your biggest single drag." |
| **Utilization** | 30% | Per-card and aggregate. Identifies worst offender: "78% utilization on Chase Freedom is costing ~40-60 points." |
| **Length of History** | 15% | Average age, oldest account, newest account. Flags thin files. |
| **Credit Mix** | 10% | Installment vs revolving ratio. Thin file detection (fewer than 3 account types). |
| **New Inquiries** | 10% | Hard pulls in last 12/24 months. Rate shopping window detection (auto/mortgage clusters). |

**Per-factor output:**
- `contribution_estimate` — estimated point cost (e.g., "utilization is costing ~40-60 points")
- `specific_items` — the accounts/events causing the drag, ranked by impact
- `remediation_estimate` — estimated point gain from fixing the worst item
- `status` — good / needs_attention / critical (drives UI color coding)

### Statistical Outcome Framing (CROA-Safe)

Instead of promises ("we'll raise your score 50 points"), the diagnostic uses observed outcome statements:

- "Users with similar profiles who paid down their highest utilization card first gained an average of 47 points in 90 days"
- "Disputes of inaccurate late payments had a 34% success rate and resulted in an average 28-point increase"

This framing is **factual reporting of historical outcomes, not a guarantee** — a much stronger position under CROA than typical credit repair language. All statistical claims must cite their data source category (community data, own user outcomes, bureau documentation).

**Compliance requirement:** All diagnostic text passes through `CROAComplianceValidator` with a new `ContentType.DIAGNOSTIC_LANGUAGE` before reaching the user. Same gating pattern as simulation and path recommendations.

### How It Connects to Existing Architecture

The diagnostic service is a *consumer* of existing infrastructure, not a replacement:

| Existing System | How Diagnostic Uses It |
|---|---|
| **Score simulation engine** | Diagnostic tells the user *which* action to simulate first. "Your utilization is the primary drag — try simulating a pay-down on Chase Freedom." |
| **Path generation** (`ClaudeCreditService.calculate_paths()`) | Diagnostic output feeds in as enriched context. Instead of raw account data, Claude gets "utilization is the primary drag, 78% on Chase, estimated 40-60 point recovery." Better context → better paths. |
| **Path ranking** | Diagnostic provides the *why* behind the ranking. "Recommended path focuses on utilization first because it's your highest-impact factor." |
| **Recalculation engine** | When scores change, diagnostic updates the factor breakdown: "Your utilization factor improved from -45pts to -12pts after paying down Chase." |
| **Accounts + Scores data** | Direct DB reads — accounts for utilization/mix/age calculations, scores for trend analysis. |

### Implementation Approach

**Phase 4 MVP: Rule-based diagnostic.** Utilization math is deterministic. Late payment impact follows known FICO curves (30-day vs 60-day vs 90-day, recency decay). Inquiry impact follows documented decay patterns. No ML required for a useful diagnostic.

**Phase 6+: Trained prediction model.** Gradient boosted trees (LightGBM/XGBoost) for tabular financial data. Training data from own user outcomes over time. Fine-tuned LLM for natural language explanations calibrated to individual profiles.

### Service Design

**Location:** `app/services/credit_diagnostic.py`

**Key methods:**
- `generate_diagnostic(user_id, db)` → `DiagnosticReport` — full 5-factor breakdown
- `assess_payment_history(accounts, scores)` → `FactorAssessment`
- `assess_utilization(accounts)` → `FactorAssessment` — per-card and aggregate
- `assess_credit_age(accounts)` → `FactorAssessment`
- `assess_credit_mix(accounts)` → `FactorAssessment`
- `assess_inquiries(accounts, scores)` → `FactorAssessment`
- `rank_remediation_actions(factors)` → ordered list of highest-impact actions

**No AI dependency for MVP.** Pure computation from account/score data + known FICO factor curves. Claude integration is optional (for generating natural language summaries of the diagnostic) and degrades gracefully.

**Caching:** Diagnostic results cached per user with invalidation on profile changes (same triggers as recalculation: score change ≥10pts, utilization change ≥5pp, new account, dispute resolved).

### Statistical Data Sources

| Source | Data Type | Phase |
|---|---|---|
| FICO scoring documentation | Factor weight ranges, known curves | Phase 4 MVP |
| Community data (myFICO forums, Credit Karma) | Reported outcomes by profile type | Phase 4 MVP |
| Own user outcomes | Actual before/after data from Scorecard users | Phase 6+ (requires sufficient user base) |
| Bureau scoring model documentation | Model-specific weight variations | Phase 4 MVP |

### API Endpoints (Built — Step 4b)

- `GET /api/v1/diagnostic` — current diagnostic for authenticated user (cached, regenerates on staleness)
- `GET /api/v1/diagnostic/history` — historical diagnostics (shows factor improvement over time)
- `POST /api/v1/diagnostic/refresh` — force regeneration (respects frequency cap, 1/hour)

### Implementation Notes (Step 4b)

- **Model:** `DiagnosticResult` — append-only, JSONB `report_data`, RLS via UserOwnedMixin
- **Migration:** 0011 — `diagnostic_results` table with `(user_id, generated_at DESC)` index, RLS policy, SELECT+INSERT grants
- **Enums:** `DiagnosticFactor`, `FactorStatus`, `StalenessTrigger` (app-level `str, enum.Enum`)
- **Service:** `app/services/credit_diagnostic.py` — pure-function assessors, caching via `get_cached_or_generate()`, staleness detection (score >=10pt, utilization >=5pp, new account)
- **Products contextualization:** Threshold references for score (min_fico_score) and utilization (max_utilization) from active products
- **Compliance:** `ContentType.DIAGNOSTIC_LANGUAGE` routes through diagnostic + simulation + guarantee rule sets
- **Tests:** 79 new tests (60+ unit, 19 compliance, 5 integration RLS)

### Frontend Dashboard (Built — Step 4c)

- **Route:** `/credit-builder/diagnostic`
- **Components:** `diagnostic-header.tsx` (score + potential + progress bar), `diagnostic-factor-card.tsx` (per-factor card with status badge, impact range, specific items), `next-action-card.tsx` (top ranked action CTA)
- **Carousel:** Inline scroll-snap with dot navigation, primary_drag_factor sorted first
- **Mock fallback:** `useDiagnostic()` hook catches 422 (no data yet) and returns mock report with `user_id: "mock"` sentinel → `SimulationDisclaimer` shown
- **API client:** 6 diagnostic interfaces + 3 product interfaces, `api.diagnostic.get/history/refresh` + `api.products.list/getDetail`
- **State:** `useDiagnosticStore` (Zustand, no persist) — selectedFactor, lastRefreshAt
- **Navigation:** Credit Builder layout updated to `Diagnostic | Paths | Simulate`
- **Tests:** 36 new frontend tests (105 total), `pnpm build` clean

### Outcome Enrichment (Built — Step 4f)

The diagnostic service integrates outcome data from `OutcomeStatsService` to enhance factor assessments with real user outcome statistics.

**How it works:**
1. `_enrich_factors_with_outcome_data(factors, db)` is called after factor assessment
2. For each factor, queries `OutcomeStatsService` for products where that factor is a common drag
3. If sufficient data exists (MIN_SAMPLE_SIZE = 20 outcomes), switches `data_source` from `"community_data"` to `"own_user_outcomes"` and updates `statistical_framing` with actual approval rates
4. `OutcomeStatsService.should_update_data_confidence()` recommends upgrading product `data_confidence` from `estimated`/`community` to `verified` when ≥20 outcomes exist

**Key design decisions:**
- Enrichment uses a non-RLS session (`get_session_local()`) for cross-user aggregation — Celery tasks run outside request context
- MIN_SAMPLE_SIZE prevents statistical claims from small samples
- `data_source` field on each factor tracks provenance: `"community_data"` (default) vs `"own_user_outcomes"` (enriched)
- All enriched statistical framing passes through CROA compliance validation

**Data flow:**
```
User reports outcome (POST /outcomes)
  → ProductOutcome stored with diagnostic_snapshot_id
  → OutcomeStatsService.get_product_approval_rate() aggregates cross-user data
  → Next diagnostic generation calls _enrich_factors_with_outcome_data()
  → Factor statistical_framing updated with real approval rates
  → data_source switches to "own_user_outcomes"
```

### Recommended Tools

| Tool | Action | Purpose |
|---|---|---|
| Rule-based engine (custom) | ADD | FICO factor curves, deterministic calculations |
| Community data aggregation | ADD | Statistical outcome data for CROA-safe framing |
| LightGBM/XGBoost | KEEP (Phase 6+) | Trained prediction model for personalized estimates |
| scikit-learn | KEEP (Phase 6+) | Model training and evaluation |
