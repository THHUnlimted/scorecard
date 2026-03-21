# Scorecard — Products & Approval Matching

> Source: Phase 4 planning notes, February 2026
> Scope: Card/product criteria database, approval matching logic, affiliate monetization surface
> Last updated: 2026-03-06 (Step 4g — Phase 4 complete, outcome tracking endpoints documented)

---

## Purpose

The Products API is a structured data store for credit card and loan underwriting criteria. It powers two downstream features: the CreditDiagnosticService (which uses product thresholds to contextualize factor assessments) and the Card Recommendations page (the primary affiliate monetization surface).

This is **not** a recommendation engine — it's a criteria database with matching logic. The intelligence comes from the diagnostic service; the products catalog provides the match targets.

---

## 1. Product Data Model

Each product record captures the underwriting criteria a user must meet for approval. These are derived from issuer disclosure documents, community-reported data points, and (eventually) partnership agreements.

### Required Fields

| Field | Type | Description |
|---|---|---|
| `id` | UUID | Primary key |
| `issuer` | String | Card issuer (e.g., "Chase", "Capital One", "Discover") |
| `product_name` | String | Product name (e.g., "Sapphire Preferred", "Venture X") |
| `product_type` | Enum | credit_card, personal_loan, auto_loan, secured_card |
| `category` | Enum | travel, cash_back, balance_transfer, student, business, secured, rewards |
| `min_fico_score` | Integer (nullable) | Minimum FICO score (general threshold) |
| `preferred_scoring_model` | Enum (nullable) | Which FICO model the issuer typically pulls (e.g., fico_bankcard_8) |
| `preferred_bureau` | Enum (nullable) | Which bureau the issuer typically pulls from |
| `min_income` | Integer (nullable) | Minimum annual income |
| `max_utilization` | Float (nullable) | Maximum acceptable utilization (0.0–1.0) |
| `max_dti` | Float (nullable) | Maximum debt-to-income ratio |
| `min_account_age_months` | Integer (nullable) | Minimum credit history length |
| `max_inquiries_12mo` | Integer (nullable) | Maximum hard inquiries in last 12 months |
| `special_requirements` | JSONB (nullable) | Issuer-specific criteria (e.g., "5/24 rule" for Chase) |
| `annual_fee` | Integer | Annual fee in cents |
| `signup_bonus_description` | Text (nullable) | Current signup bonus (updated manually) |
| `affiliate_url` | String (nullable) | Affiliate link (encrypted at rest) |
| `affiliate_commission_cents` | Integer (nullable) | Commission per approved application |
| `is_active` | Boolean | Whether product is currently offered |
| `data_confidence` | Enum | verified (issuer docs), community (forum data), estimated (inference) |
| `last_verified_at` | DateTime | When criteria were last verified |
| timestamps | DateTime | created_at, updated_at |

### Nullable Criteria Philosophy

Not all criteria are known for every product. A `NULL` field means "unknown," not "no requirement." Matching logic treats `NULL` as "cannot disqualify" — the product still appears in results but with lower confidence.

---

## 2. API Endpoints (Implemented)

### Public-facing (authenticated) — ✅ Steps 4a + 4d
- `GET /api/v1/products` — list with filtering (issuer, category, product_type, min_score)
- `GET /api/v1/products/{id}` — full criteria detail
- `GET /api/v1/products/recommendations` — personalized recommendations via ApprovalMatchingService
- `POST /api/v1/products/{id}/apply` — affiliate click logging (structured `logger.info()`)

### Admin (internal use — guarded by ADMIN_USER_IDS env var) — ✅ Step 4a
- `POST /api/v1/admin/products` — create product
- `PUT /api/v1/admin/products/{id}` — update product criteria
- `DELETE /api/v1/admin/products/{id}` — soft delete (set `is_active = false`)
- `POST /api/v1/admin/products/seed` — bulk import from structured JSON

**Note:** Admin endpoints use `get_admin_user_id()` dependency — checks `ADMIN_USER_IDS` env var. Full RBAC is Phase 6+.

---

## 3. Approval Matching Logic — ✅ Implemented (Step 4d)

**Service:** `app/services/approval_matching.py` (pure-function pattern, same as `credit_diagnostic.py`)

### Matching Algorithm

For a given user profile, the ApprovalMatchingService:

1. **Build profile:** `build_user_credit_profile()` assembles `UserCreditProfile` from User + Accounts + Scores (aggregate utilization, DTI, accounts opened in 24mo, average account age)
2. **Select score:** `_select_score_for_product()` uses fallback chain: exact model+bureau → same model any bureau → FICO 8 with 5% penalty → any score with 10% penalty
3. **Evaluate criteria:** 5 criterion evaluators (credit_score 0-30pts, utilization 0-15pts, DTI 0-15pts, account_age 0-10pts, inquiries 0-10pts) + data confidence bonus (+5 verified, -5 estimated) + special requirements bonus (+10 pass, -5 fail)
4. **Filter:** Hard-fail on score >50pts below minimum, income below minimum, Chase 5/24 fail
5. **Rank:** Order by likelihood descending
6. **Classify:** `classify_match()` — Outstanding >=85, Very Good >=70, Good >=55, Fair >=40, Low Match <40

### Scoring-Model-Aware Matching

Different products use different FICO models. The `preferred_scoring_model` + `preferred_bureau` fields drive score selection. Fallback chain applies penalty to account for model differences.

### Special Requirements (Implemented)

- **Chase 5/24:** Count `accounts_opened_last_24mo`, hard-fail if >=5
- **pulls_all_three_bureaus:** Use lowest bureau score for evaluation
- **secured_deposit:** Info-only display (no scoring impact)
- **max_new_accounts_24mo:** Evaluated against profile, pass/fail with count
- **max_*_cards patterns:** Dynamic handler for issuer card limits (e.g., `max_amex_credit_cards`, `max_capital_one_cards`, `max_discover_cards`) — shows limit as info
- **20+ known keys with human-readable descriptions:** `charge_card`, `existing_amex_soft_pull`, `amex_apply_with_confidence`, `once_per_lifetime_bonus`, `one_card_per_5_days`, `two_cards_per_90_days`, `one_app_per_6mo`, `no_sapphire_bonus_48mo`, `no_current_sapphire`, `no_bonus_48mo`, `no_bonus_24mo`, `citi_48mo_bonus_rule`, `secured_deposit_required`, `requires_bank_account`, `no_pending_bankruptcy`, `student_status_required`, `good_grade_bonus`, `auto_review_6mo`, `auto_review_7mo`, `credit_tier`
- **Metadata keys skipped:** `description`, `deposit_range_cents`, `credit_limit_cents`, `min_credit_limit` — these are config data, not user-facing requirements
- **Unknown keys:** Fallback formats the key as Title Case (no longer shows raw `Requirement: key_name`)

### Dataclasses

`UserCreditProfile`, `CriterionResult`, `SpecialRequirementResult`, `ApprovalResult`, `ProductRecommendation`

---

## 4. Data Sources

| Source | Reliability | Update Frequency |
|---|---|---|
| Issuer disclosure documents | High | Quarterly review |
| Community data (myFICO, Credit Karma forums) | Medium | Ongoing aggregation |
| Partnership agreements | High | Per-agreement |
| Inference from approval/denial outcomes | Growing | ✅ OutcomeStatsService aggregates cross-user data; `should_update_data_confidence()` recommends upgrade when >= 20 outcomes (Step 4f) |

### Seeding Strategy

Phase 4 MVP starts with **15 products across 5 issuers** (Chase, Capital One, Amex, Discover, Citi) manually seeded from issuer disclosure documents and community data (CreditBoards, myFICO, Doctor of Credit). This covers secured → premium tiers and validates the matching logic.

**Seed file:** `scorecard-api/data/products_seed.json` — on `main` in `scorecard-api/data/`. On startup, if the products table is empty, `seed_products()` auto-loads this file (15 products). Admin re-seed via `POST /api/v1/admin/products/seed?force=true`.

API enum fields (`product_type`, `category`, `data_confidence`) accept snake_case values. Backend `coerce_enum()` makes input case-insensitive.

Scale to 50+ products as data confidence improves and partnerships are established.

---

## 5. Affiliate Transparency (FTC Compliance)

- All product recommendations carry visible "Advertiser Disclosure" labeling
- "Offers from our partners" copy preserved from HTML prototype
- Affiliate links clearly distinguished from editorial content
- Disclosure is not buried — it appears at the top of the Card Recommendations page
- See `docs/COMPLIANCE.md` for full FTC affiliate guidelines

---

## 6. Connection to Other Systems

| System | How Products Connects |
|---|---|
| **CreditDiagnosticService** | Products thresholds inform factor assessments ("your score is 30 points below the Chase Sapphire threshold") |
| **Score Builder** (current) | Phase 3's static mock data replaced by live products data |
| **Card Recommendations** (new) | Primary consumer — ranked product list with approval odds |
| **Outcome tracking** | ✅ User reports approval/denial → OutcomeStatsService aggregates cross-user stats → enriches CreditDiagnosticService factor framing (Step 4f). Endpoints: POST/GET/GET/{id}/PATCH `/api/v1/outcomes`. Frontend UI deferred to Phase 5 (4f-patch skipped). |
| **Notification system** | "Your score just crossed the threshold for Capital One Venture" alerts |

---

## Recommended Tools

| Tool | Action | Purpose | Status |
|---|---|---|---|
| PostgreSQL matching queries | ADD | Core operation: given profile → query catalog → rank by approval likelihood | ⬜ Phase 4 |
| Credit Karma/NerdWallet patterns | ADD | Study public filter/sort for data model inspiration | ⬜ Reference only |
| Meilisearch | ADD (if needed) | Faceted search if product catalog grows beyond ~100 products | ⬜ Phase 4 (if needed) |
