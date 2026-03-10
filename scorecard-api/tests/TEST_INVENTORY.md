# Test Inventory — Scorecard API

Generated: Step 3c / Updated: Step 5f
Python: 3.12.12
Pytest: 8.4.2

## Unit Tests (tests/)

| Test file | Collected | Added in step | Notes |
|---|---|---|---|
| test_account_endpoints.py | 11 | 3b | Account CRUD endpoints |
| test_ai_paths.py | 11 | 3c | AI path generation, tool schema, retry, degradation |
| test_ai_schemas.py | 32 | 2a | +8 from parametrize (5 letter types x 2 checks) |
| test_approval_matching.py | 46 | 4d | ApprovalMatchingService: score fallback, criteria, special requirements |
| test_audit_boundary.py | 7 | 2d | Audit logging boundary tests |
| test_auth_gap.py | 2 | 2g/3a | 1 xfail remaining |
| test_compliance_diagnostic.py | 19 | 4b | DIAGNOSTIC_LANGUAGE compliance checks |
| test_compliance_paths.py | 6 | 3c | PATH_RECOMMENDATION compliance checks |
| test_compliance_simulation.py | 15 | 3b | SCORE_PREDICTION compliance checks |
| test_compliance_status.py | 8 | 2c | Compliance status model tests |
| test_compliance_validator.py | 66 | 2c/3g | +3 from ContentType parametrize meta-test (3g), +1 (4b) |
| test_diagnostic.py | 60 | 4b | CreditDiagnosticService: 5 assessors, caching, staleness |
| test_disputes_list.py | 6 | 2g | Disputes list endpoint tests |
| test_disputes_pagination.py | 8 | 5e | Disputes list pagination: page/per_page params, max cap, total count |
| test_encryption.py | 11 | 2d | Field-level encryption tests |
| test_errors.py | 2 | 2b | Structured error response tests |
| test_full_journey.py | 2 | 3g | E2E user lifecycle + score change recalculation |
| test_gap_detection.py | 21 | 2e | Gap detection service |
| test_gap_endpoints.py | 13 | 2e | Gap API endpoint tests |
| test_ge_codepath.py | 5 | 2e/2g-patch | 4 mock tests + 1 real GE test |
| test_health.py | 6 | 2a | Health endpoint tests |
| test_hook_failure.py | 3 | 2e | Workflow hook failure handling |
| test_jwt_middleware.py | 17 | 3a | JWT auth middleware tests |
| test_letter_download.py | 11 | 2c | Letter download endpoint tests |
| test_letter_encryption.py | 5 | 2d | Letter PII encryption tests |
| test_letter_endpoints.py | 10 | 2c | Letter generation endpoint tests |
| test_letter_path_stripping.py | 7 | 5e | Letter API path stripping: docx_path/pdf_path → has_docx/has_pdf |
| test_letter_service.py | 22 | 2c | +4 from parametrize (letter types) |
| test_normalization.py | 28 | 2e | Tradeline normalization tests |
| test_notifications.py | 35 | 4e | Notification endpoints, Novu service, Celery tasks |
| test_outcomes.py | 33 | 4f | Outcome endpoints, OutcomeStatsService, diagnostic enrichment |
| test_path_endpoints.py | 16 | 3c | Path generation, list, get, step updates |
| test_path_generation_service.py | 8 | 3e | Extracted path generation service tests |
| test_path_models.py | 18 | 3c | Model instantiation, enums, versioned, mixins |
| test_path_service.py | 19 | 3c | DAG validation, financial constraints, step order |
| test_pdf_service.py | 6 | 2c | PDF export service tests |
| test_product_endpoints.py | 43 | 4a | Product CRUD, admin guard, seed, public/admin responses |
| test_production_config.py | 6 | 5c | Production startup validation: superuser URL, issuer checks |
| test_rate_limiting.py | 4 | 5e | slowapi rate limiting: exempt health, 429 format, AI stricter limit |
| test_recalculation.py | 31 | 3e | Recalculation endpoints, triggers, Celery task |
| test_recalculation_service.py | 37 | 3e | Recalculation service: detect changes, compute diff, carry-over |
| test_rls.py | 0 | 2a/2g-patch | Empty — integration tests superseded |
| test_score_endpoints.py | 9 | 3b | Score recording, listing, latest |
| test_score_simulation.py | 53 | 3b | Score simulation engine (rule-based) |
| test_security_headers.py | 6 | 5e/5f | Security headers: HSTS, nosniff, DENY on health, auth, 404, 401 |
| test_simulation_endpoints.py | 8 | 3b | Simulation estimate + history |
| test_step_endpoints.py | 10 | 3d | Step workflow endpoints (start, complete, fail, progress, contingency) |
| test_step_verification.py | 19 | 3g | Auto-verification Celery task: score/account criteria + full task |
| test_step_workflow.py | 21 | 3d/3g | StepWorkflowService: transitions, deps, carry-over (+4 in 3g) |
| test_user_endpoints.py | 7 | 3b | User profile CRUD |
| test_workflow.py | 44 | 2d | Dispute state machine tests |
| test_workflow_endpoints.py | 11 | 2d | Workflow API endpoint tests |
| **Unit total** | **908** | | 907 pass + 1 xfail |

## Integration Tests (tests/integration/)

| Test file | Collected | Added in step | Notes |
|---|---|---|---|
| test_e2e.py | 1 | 2g | Full dispute lifecycle E2E |
| test_encryption_docker.py | 4 | 2g | PII encryption against real Postgres |
| test_phase3b_encryption.py | 2 | 3b | User email + account number encryption at rest |
| test_phase3b_rls.py | 8 | 3b | RLS for users, accounts, scores, score_simulations |
| test_phase3c_rls.py | 4 | 3c | RLS for credit_paths, path_steps |
| test_phase3d_rls.py | 4 | 3g | RLS for path_step_transitions, path_recalculations |
| test_rls_comprehensive.py | 10 | 2g/2g-patch | ORM-level RLS for all 5 tables |
| test_rls_docker.py | 5 | 2g | Raw SQL RLS isolation tests |
| test_diagnostic_rls.py | 5 | 4b | RLS for diagnostic_results, JSONB structure |
| test_notifications_rls.py | 5 | 4e | RLS for notifications + notification_preferences |
| test_outcomes_rls.py | 5 | 4f | RLS for product_outcomes, FK constraints |
| test_phase4_pipeline.py | 3 | 4g | Full Phase 4 pipeline: diagnostic -> recs -> outcomes |
| test_notification_pipeline.py | 3 | 4g | Notification lifecycle: all types, preferences, isolation |
| test_cross_phase_journey.py | 1 | 4g | Phase 2-4 user journey: dispute -> diagnostic -> recs -> outcome |
| **Integration total** | **60** | | Requires Docker Postgres |

## Grand Total: 968 collected (908 unit + 60 integration), 907 unit pass + 1 xfail + 60 integration pass

## Frontend Tests (scorecard-web)

| Test file | Tests | Added in step | Notes |
|---|---|---|---|
| credit-builder/progress-bar.test.tsx | 3 | 3f-patch | Percentage clamping, render |
| credit-builder/step-card.test.tsx | 4 | 3f-patch | Title, status badge, ring highlight |
| credit-builder/step-actions.test.tsx | 7 | 3f-patch | 7 status variants x correct buttons |
| credit-builder/step-verification.test.tsx | 4 | 3f-patch | Null when no type, labels |
| credit-builder/step-contingencies.test.tsx | 2 | 3f-patch | Null for empty, renders options |
| credit-builder/score-range-bar.test.tsx | 3 | 3f-patch | Model name, positive=green, negative=red |
| credit-builder/simulation-disclaimer.test.tsx | 2 | 3f-patch | Text content, role="alert" |
| credit-builder/action-params-form.test.tsx | 7 | 3f-patch | Correct fields per action type |
| credit-builder/recalculation-banner.test.tsx | 2 | 3f-patch/5a | Show/dismiss (localStorage removed in 5a) |
| credit-builder/paths/page.test.tsx | 3 | 3g | Path Selection page: loading, empty, data render |
| credit-builder/simulate/page.test.tsx | 2 | 3g | Simulation page: header, action buttons |
| score-builder/hero-card.test.tsx | 3 | 3f-patch | Brand/name, badge, offer link |
| score-builder/approval-badge.test.tsx | 5 | 3f-patch | 5 levels (incl. Low Match) + correct colors, aria-label |
| score-builder/score-goal.test.tsx | 3 | 3f-patch | Current/target scores, model label |
| score-builder/factor-card.test.tsx | 3 | 3f-patch | Factor name, status badge, percentile |
| score-builder/factor-gauge.test.tsx | 3 | 3f-patch | Valid range, aria-label, null for invalid |
| score-builder/percentile-bar.test.tsx | 4 | 3f-patch | Active blocks count, text, clamp, aria |
| score-builder/tip-card.test.tsx | 2 | 3f-patch | Tip text, heading |
| score-builder/factor-carousel.test.tsx | 3 | 3f-patch | All cards + tip, dot nav count, carousel |
| stores/use-path-store.test.ts | 4 | 3f-patch | Initial null, setter, persist key |
| stores/use-simulation-store.test.ts | 4 | 3f-patch | Initial state, setters, reset |
| diagnostic/diagnostic-header.test.tsx | 7 | 4c | Score display, progress bar, timestamps, disclaimer, refresh |
| diagnostic/diagnostic-factor-card.test.tsx | 10 | 4c | Status badges, hex colors, impact range, selection, click |
| diagnostic/next-action-card.test.tsx | 5 | 4c | Action text, simulate link, conditional Go to Step |
| diagnostic/page.test.tsx | 6 | 4c | Loading, error, 5 factors, mock disclaimer, next action |
| stores/use-diagnostic-store.test.ts | 3 | 4c | Initial state, selectedFactor, lastRefreshAt |
| recommendations/advertiser-disclosure.test.tsx | 3 | 4d | Header text, expanded default, toggle collapse |
| recommendations/product-filter-bar.test.tsx | 4 | 4d | All tabs, active highlight, category click, sort change |
| recommendations/product-card.test.tsx | 5 | 4d | Name+issuer, badge level, criteria checklist, apply, fee |
| recommendations/page.test.tsx | 5 | 4d | Render with recs, loading, empty no-scores, filter, apply |
| recommendations/outcome-sheet.test.tsx | 5 | 5a | 3 outcome buttons, conditional fields, submit/skip |
| notifications/notification-badge.test.tsx | 3 | 5a | Bell icon, unread count, click toggle |
| notifications/notification-dropdown.test.tsx | 4 | 5a | Item list, timeAgo, mark-read, empty state |
| hooks/use-outcomes.test.ts | 6 | 5a | React Query hooks: list, detail, report, update |
| hooks/use-notifications.test.ts | 5 | 5a | React Query hooks: list, unread count, mark read |
| onboarding/onboarding-guard.test.tsx | 5 | 5b | Routing guard: redirect, loading, skip if complete |
| onboarding/page.test.tsx | 12 | 5b | 5-slide wizard: navigation, validation, API submission |
| stores/use-onboarding-store.test.ts | 6 | 5b | Persist middleware, setScoreSource auto-populate, completeOnboarding |
| **Frontend total** | **167** | | All pass (Vitest + Testing Library), 38 test files |

## Test Helpers (tests/)

| File | Description | Added in step |
|---|---|---|
| helpers.py | `assert_error_response()` for structured error checking | 3c |
| conftest.py | `auth_headers_for()`, `create_test_token()`, `MockJWKSClient` | 3a |
| README.md | Mock target reference docs, running instructions, `client.app` pattern | 3g/5f |
| SQLITE_DEBT.md | SQLite workaround inventory + Phase 4 evaluation | 2c/3g/4g |

## xfailed Tests

| Test | Reason |
|---|---|
| test_auth_gap.py::test_gaps_list_rejects_fabricated_user_id | Auth gap test — 1 remaining xfail |

## Removed Tests (with justification)

| Test | Original file | Reason for removal |
|---|---|---|
| test_user_a_cannot_see_user_b_disputes | test_rls.py | Superseded by test_rls_docker.py |
| test_user_a_sees_own_disputes | test_rls.py | Superseded by test_rls_comprehensive.py |
