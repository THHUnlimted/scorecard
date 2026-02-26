# Scorecard — Credit Building Intelligence

> Source: Technical Specification v1.0, February 2026
> Scope: Score simulation, personalized paths, progress tracking, path recalculation
> Last updated: 2026-02-25 (Phase 2 infrastructure notes added, repo initialized)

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
