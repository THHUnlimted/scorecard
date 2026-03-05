# Scorecard — Products & Approval Matching

> Source: Phase 4 planning notes, February 2026
> Scope: Card/product criteria database, approval matching logic, affiliate monetization surface
> Last updated: 2026-02-27 (Phase 4 staging — initial specification)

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

## 2. API Endpoints (Planned)

### Public-facing (authenticated)
- `GET /api/v1/products` — list with filtering (issuer, category, product_type, min_score)
- `GET /api/v1/products/{id}` — full criteria detail
- `GET /api/v1/products/recommendations` — personalized recommendations based on user profile + diagnostic

### Admin (internal use — guarded by admin role or separate admin middleware)
- `POST /api/v1/admin/products` — create product
- `PUT /api/v1/admin/products/{id}` — update product criteria
- `DELETE /api/v1/admin/products/{id}` — soft delete (set `is_active = false`)
- `POST /api/v1/admin/products/seed` — bulk import from structured JSON

**Note:** Admin endpoints are Phase 4 scope but do NOT need to be user-facing. A simple admin guard (e.g., check against a hardcoded admin user_id list or Clerk metadata) is sufficient for MVP. Full RBAC is Phase 5+.

---

## 3. Approval Matching Logic

### Matching Algorithm

For a given user profile + diagnostic output, the matching engine:

1. **Filter:** Exclude products where user definitively fails a hard criterion (score < min_fico_score, income < min_income)
2. **Score:** For remaining products, compute an approval likelihood score based on how well the user meets each criterion
3. **Rank:** Order by approval likelihood descending
4. **Classify:** Map likelihood to badge (Outstanding ≥ 85%, Very Good ≥ 70%, Good ≥ 55%, Fair ≥ 40%)

### Scoring-Model-Aware Matching

Different products use different FICO models. A user with FICO 8 = 740 but FICO Bankcard 8 = 710 should be matched against the correct model per product. The `preferred_scoring_model` field drives this.

If the user doesn't have a score for the product's preferred model, fall back to FICO 8 with reduced confidence.

### Special Requirements

Some issuers have unique rules:
- **Chase 5/24:** Deny if user has opened 5+ new accounts in 24 months
- **Amex once-per-lifetime:** Deny if user previously held the same card
- **Income + existing relationship:** Some issuers favor existing customers

These are encoded in `special_requirements` JSONB and evaluated by product-specific rule handlers.

---

## 4. Data Sources

| Source | Reliability | Update Frequency |
|---|---|---|
| Issuer disclosure documents | High | Quarterly review |
| Community data (myFICO, Credit Karma forums) | Medium | Ongoing aggregation |
| Partnership agreements | High | Per-agreement |
| Inference from approval/denial outcomes | Growing | As user base grows (Phase 5+) |

### Seeding Strategy

Phase 4 MVP starts with **15 products across 5 issuers** (Chase, Capital One, Amex, Discover, Citi) manually seeded from issuer disclosure documents and community data (CreditBoards, myFICO, Doctor of Credit). This covers secured → premium tiers and validates the matching logic.

**Seed file:** `scorecard-api/data/products_seed.json` — committed on `phase-4/seed-data` branch. Step 4a imports this via `POST /api/v1/admin/products/seed` endpoint or direct Alembic data migration.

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
| **Outcome tracking** | User reports approval/denial → feeds back into data_confidence |
| **Notification system** | "Your score just crossed the threshold for Capital One Venture" alerts |

---

## Recommended Tools

| Tool | Action | Purpose | Status |
|---|---|---|---|
| PostgreSQL matching queries | ADD | Core operation: given profile → query catalog → rank by approval likelihood | ⬜ Phase 4 |
| Credit Karma/NerdWallet patterns | ADD | Study public filter/sort for data model inspiration | ⬜ Reference only |
| Meilisearch | ADD (if needed) | Faceted search if product catalog grows beyond ~100 products | ⬜ Phase 4 (if needed) |
