/**
 * Mock API data for design mode.
 * Simulates a BRAND NEW user — no profile, no data.
 * The OnboardingGuard will redirect to /onboarding.
 *
 * After onboarding completes (POST /users/profile, POST /scores, POST /accounts),
 * the mock switches to "post-onboarding" state with user data populated.
 */

const USER_ID = "design_user_001";
const NOW = "2026-03-15T12:00:00Z";

// ─── Mutable state (toggled by mock mutations) ──────────────────

let _profileCreated = false;
let _scores: typeof POST_ONBOARDING_SCORES = [];
let _accounts: typeof POST_ONBOARDING_ACCOUNTS = [];

/** Reset mock state (useful for testing fresh onboarding again) */
export function resetDesignModeState() {
  _profileCreated = false;
  _scores = [];
  _accounts = [];
}

// ─── Post-onboarding data (populated after wizard completes) ────

const POST_ONBOARDING_SCORES = [
  {
    id: "score-tu-1",
    user_id: USER_ID,
    bureau: "transunion",
    scoring_model: "FICO\u00AE 8",
    score_value: 647,
    source: "credit_report",
    score_date: "2026-03-14",
    created_at: NOW,
  },
];

const POST_ONBOARDING_ACCOUNTS = [
  {
    id: "acct-1",
    user_id: USER_ID,
    creditor_name: "American Express",
    account_type: "credit_card",
    account_number_last4: "6946",
    current_balance: 32.0,
    credit_limit: 31000.0,
    monthly_payment: 32.0,
    payment_status: "current",
    date_opened: "2024-06-01",
    date_closed: null,
    last_payment_date: "2026-02-04",
    late_payments_30: 0,
    late_payments_60: 0,
    late_payments_90: 0,
    is_authorized_user: true,
    bureau: "transunion",
    created_at: NOW,
    updated_at: NOW,
  },
  {
    id: "acct-2",
    user_id: USER_ID,
    creditor_name: "Wells Fargo Card Services",
    account_type: "credit_card",
    account_number_last4: "2353",
    current_balance: 198.0,
    credit_limit: 16000.0,
    monthly_payment: 25.0,
    payment_status: "current",
    date_opened: "2017-12-13",
    date_closed: null,
    last_payment_date: "2026-02-03",
    late_payments_30: 0,
    late_payments_60: 0,
    late_payments_90: 0,
    is_authorized_user: true,
    bureau: "transunion",
    created_at: NOW,
    updated_at: NOW,
  },
];

// ─── Empty collections ──────────────────────────────────────────

const EMPTY: never[] = [];

// ─── Diagnostic Report (5-factor FICO analysis for 647 score) ───

const DIAGNOSTIC_REPORT = {
  user_id: USER_ID,
  factors: [
    {
      factor_name: "Payment History",
      weight: 0.35,
      status: "good",
      contribution_estimate_low: 0,
      contribution_estimate_high: 0,
      specific_items: [],
      remediation_estimate_low: 0,
      remediation_estimate_high: 0,
      recommended_action: "Continue making on-time payments. Your payment history is clean across all 8 accounts.",
      statistical_framing: "100% on-time payment rate across all reported accounts",
      data_source: "transunion",
    },
    {
      factor_name: "Credit Utilization",
      weight: 0.30,
      status: "excellent",
      contribution_estimate_low: 0,
      contribution_estimate_high: 0,
      specific_items: [
        {
          account_id: "acct-1",
          creditor_name: "American Express",
          description: "0.1% utilization ($32 / $31,000 limit)",
          impact_estimate_low: 0,
          impact_estimate_high: 0,
          recommended_action: "Utilization is well below the 30% threshold. No action needed.",
        },
        {
          account_id: "acct-2",
          creditor_name: "Wells Fargo Card Services",
          description: "1.2% utilization ($198 / $16,000 limit)",
          impact_estimate_low: 0,
          impact_estimate_high: 0,
          recommended_action: "Utilization is well below the 30% threshold. No action needed.",
        },
      ],
      remediation_estimate_low: 0,
      remediation_estimate_high: 0,
      recommended_action: "Your overall utilization is under 1% — excellent. Maintain low balances.",
      statistical_framing: "Overall utilization: 0.5% ($230 used across $47,000 in limits)",
      data_source: "transunion",
    },
    {
      factor_name: "Credit Age",
      weight: 0.15,
      status: "needs_work",
      contribution_estimate_low: -30,
      contribution_estimate_high: -50,
      specific_items: [
        {
          account_id: "acct-2",
          creditor_name: "Wells Fargo Card Services",
          description: "Oldest account: ~8 years (opened Dec 2017)",
          impact_estimate_low: 0,
          impact_estimate_high: 0,
          recommended_action: "Keep this account open — it anchors your average age.",
        },
        {
          account_id: "acct-8",
          creditor_name: "MOHELA/Dept of Ed",
          description: "Newest account: ~7 months (opened Aug 2025)",
          impact_estimate_low: -10,
          impact_estimate_high: -20,
          recommended_action: "New accounts reduce average age. Avoid opening unnecessary accounts.",
        },
      ],
      remediation_estimate_low: 20,
      remediation_estimate_high: 40,
      recommended_action: "Average account age is ~3 years. This improves passively over time — avoid opening new accounts unnecessarily.",
      statistical_framing: "Average age of accounts: ~3 years. Scores above 750 typically have 7+ year averages.",
      data_source: "transunion",
    },
    {
      factor_name: "Credit Mix",
      weight: 0.10,
      status: "fair",
      contribution_estimate_low: -10,
      contribution_estimate_high: -20,
      specific_items: [
        {
          account_id: null,
          creditor_name: "Credit Cards (Authorized User)",
          description: "2 credit card accounts, both as authorized user",
          impact_estimate_low: -5,
          impact_estimate_high: -10,
          recommended_action: "Consider opening a credit card in your own name to build primary tradeline history.",
        },
        {
          account_id: null,
          creditor_name: "Installment Loans",
          description: "6 federal student loan accounts (MOHELA)",
          impact_estimate_low: 0,
          impact_estimate_high: 0,
          recommended_action: "Student loans provide installment diversity. Keep accounts in good standing.",
        },
      ],
      remediation_estimate_low: 10,
      remediation_estimate_high: 20,
      recommended_action: "You have installment loans and credit cards, but no primary cardholder accounts. A secured card in your own name would strengthen this factor.",
      statistical_framing: "2 account types present (revolving + installment). Optimal mix includes 3+ types with primary ownership.",
      data_source: "transunion",
    },
    {
      factor_name: "New Credit",
      weight: 0.10,
      status: "fair",
      contribution_estimate_low: -5,
      contribution_estimate_high: -15,
      specific_items: [
        {
          account_id: null,
          creditor_name: "Recent Inquiries",
          description: "Limited inquiry data available from single bureau report",
          impact_estimate_low: -5,
          impact_estimate_high: -10,
          recommended_action: "Limit hard inquiries to 1-2 per year. Space out applications by at least 6 months.",
        },
      ],
      remediation_estimate_low: 5,
      remediation_estimate_high: 15,
      recommended_action: "Be selective with new applications. Each hard inquiry can lower your score by 5-10 points for up to 12 months.",
      statistical_framing: "New credit inquiries typically impact scores for 12 months before fading.",
      data_source: "transunion",
    },
  ],
  primary_drag_factor: "Credit Age",
  overall_score_potential: 720,
  ranked_actions: [
    "Open a secured credit card in your own name (e.g., Discover it Secured) to establish a primary tradeline",
    "Keep all accounts current — your clean payment history is your strongest asset",
    "Maintain low utilization — your current 0.5% rate is excellent",
    "Avoid opening multiple new accounts — let existing accounts age",
    "Monitor student loan status — when repayment begins, set up autopay to protect payment history",
  ],
  generated_at: NOW,
  expires_at: "2026-04-14T12:00:00Z",
};

// ─── User Profile (created during onboarding) ──────────────────

const USER_PROFILE = {
  user_id: USER_ID,
  email: "alex.morgan@demo.com",
  display_name: "Alex Morgan",
  available_cash: null,
  monthly_income: null,
  preferences: null,
  created_at: NOW,
  updated_at: NOW,
};

// ─── Products (catalog — always available) ──────────────────────

const PRODUCTS = [
  {
    id: "prod-1",
    issuer: "Discover",
    product_name: "Discover it Secured",
    product_type: "credit_card",
    category: "secured",
    data_confidence: "high",
    preferred_scoring_model: "FICO\u00AE 8",
    preferred_bureau: "transunion",
    min_fico_score: 300,
    min_income: 15000,
    max_utilization: null,
    max_dti: null,
    min_account_age_months: null,
    max_inquiries_12mo: null,
    special_requirements: null,
    annual_fee: 0,
    signup_bonus_description: "Earn 2% cash back at gas stations and restaurants on up to $1,000 each quarter",
    is_active: true,
    last_verified_at: "2026-03-01T00:00:00Z",
    created_at: NOW,
    updated_at: NOW,
  },
  {
    id: "prod-2",
    issuer: "Capital One",
    product_name: "Capital One Quicksilver",
    product_type: "credit_card",
    category: "cash_back",
    data_confidence: "high",
    preferred_scoring_model: "FICO\u00AE 8",
    preferred_bureau: "experian",
    min_fico_score: 670,
    min_income: 25000,
    max_utilization: 0.5,
    max_dti: null,
    min_account_age_months: 12,
    max_inquiries_12mo: 4,
    special_requirements: null,
    annual_fee: 0,
    signup_bonus_description: null,
    is_active: true,
    last_verified_at: "2026-03-01T00:00:00Z",
    created_at: NOW,
    updated_at: NOW,
  },
];

// ─── Recommendations (scored against 647 FICO 8) ────────────────

const RECOMMENDATIONS = [
  {
    product: PRODUCTS[0], // Discover it Secured — min 300, easy approval
    likelihood: 0.95,
    badge: "excellent_match",
    score_used: 647,
    scoring_model_used: "FICO\u00AE 8",
    was_fallback: false,
    criteria_breakdown: [
      { criterion: "min_fico_score", product_threshold: 300, user_value: 647, status: "met", margin: 347 },
    ],
    special_requirements: [],
    disqualifying_factors: [],
  },
  {
    product: PRODUCTS[1], // Capital One Quicksilver — min 670, user is 23 pts short
    likelihood: 0.30,
    badge: "needs_work",
    score_used: 647,
    scoring_model_used: "FICO\u00AE 8",
    was_fallback: false,
    criteria_breakdown: [
      { criterion: "min_fico_score", product_threshold: 670, user_value: 647, status: "not_met", margin: -23 },
      { criterion: "max_utilization", product_threshold: 0.5, user_value: 0.005, status: "met", margin: 0.495 },
      { criterion: "min_account_age_months", product_threshold: 12, user_value: 21, status: "met", margin: 9 },
    ],
    special_requirements: [],
    disqualifying_factors: ["Score below minimum threshold by 23 points"],
  },
];

// ─── Notification Preferences (defaults) ────────────────────────

const NOTIFICATION_PREFERENCES = [
  { notification_type: "dispute_update", channel: "in_app", enabled: true },
  { notification_type: "dispute_update", channel: "email", enabled: true },
  { notification_type: "path_milestone", channel: "in_app", enabled: true },
  { notification_type: "path_milestone", channel: "email", enabled: false },
  { notification_type: "recommendation", channel: "in_app", enabled: true },
  { notification_type: "recommendation", channel: "email", enabled: false },
  { notification_type: "payment_reminder", channel: "in_app", enabled: true },
  { notification_type: "payment_reminder", channel: "email", enabled: true },
];

// ─── Route resolver ─────────────────────────────────────────────

/**
 * Resolve a mock response for a given API path.
 * Called from api-client.ts when NEXT_PUBLIC_DESIGN_MODE=true.
 *
 * Supports dynamic state: profile/scores/accounts start empty,
 * then populate when onboarding wizard "submits" via POST.
 */
export function getMockResponse<T>(path: string): T {
  const cleanPath = path.split("?")[0];
  const response = resolve(cleanPath);

  if (response === undefined) {
    console.warn(`[Design Mode] No mock data for: ${path}`);
    return {} as T;
  }

  // null means "no data" (triggers 404-like behavior in React Query)
  if (response === null) {
    return null as T;
  }

  return structuredClone(response) as T;
}

function resolve(path: string): unknown {
  // ── Health ──
  if (/^\/api\/v1\/health$/.test(path))
    return { status: "ok", correlation_id: "design-mode", version: "0.5.0" };

  // ── User profile (null before onboarding, populated after) ──
  if (/^\/api\/v1\/users\/profile$/.test(path))
    return _profileCreated ? USER_PROFILE : null;

  // ── Scores (empty before onboarding) ──
  if (/^\/api\/v1\/scores\/latest$/.test(path))
    return { scores: _scores, total: _scores.length };
  if (/^\/api\/v1\/scores$/.test(path))
    return { scores: _scores, total: _scores.length };

  // ── Accounts (empty before onboarding) ──
  if (/^\/api\/v1\/accounts$/.test(path))
    return { accounts: _accounts, total: _accounts.length };

  // ── Paths ──
  if (/^\/api\/v1\/paths\/recalculations\/[^/]+$/.test(path))
    return { recalculations: [], total: 0 };
  if (/^\/api\/v1\/paths\/recalculations$/.test(path))
    return { recalculations: EMPTY, total: 0 };
  if (/^\/api\/v1\/paths\/recalculate$/.test(path))
    return { recalculation_id: "recalc-1", status: "completed", message: "Design mode mock" };
  if (/^\/api\/v1\/paths\/[^/]+\/progress$/.test(path))
    return { total_steps: 0, completed: 0, in_progress: 0, failed: 0, skipped: 0, locked: 0, available: 0, pending: 0, percent_complete: 0 };
  if (/^\/api\/v1\/paths\/[^/]+\/steps$/.test(path))
    return { steps: EMPTY, total: 0 };
  if (/^\/api\/v1\/paths\/[^/]+\/steps\/[^/]+/.test(path))
    return {};
  if (/^\/api\/v1\/paths\/[^/]+$/.test(path))
    return {};
  if (/^\/api\/v1\/paths$/.test(path))
    return { paths: EMPTY, total: 0 };

  // ── Diagnostic (only available after profile exists) ──
  if (/^\/api\/v1\/diagnostic\/history$/.test(path))
    return _profileCreated ? [DIAGNOSTIC_REPORT] : EMPTY;
  if (/^\/api\/v1\/diagnostic\/refresh$/.test(path))
    return _profileCreated ? DIAGNOSTIC_REPORT : {};
  if (/^\/api\/v1\/diagnostic$/.test(path))
    return _profileCreated ? DIAGNOSTIC_REPORT : {};

  // ── Disputes ──
  if (/^\/api\/v1\/disputes\/[^/]+\/history$/.test(path))
    return { instance_id: "", transitions: [], correlation_id: "design-mode" };
  if (/^\/api\/v1\/disputes\/[^/]+\/state$/.test(path))
    return {};
  if (/^\/api\/v1\/disputes$/.test(path))
    return { disputes: EMPTY, total: 0, correlation_id: "design-mode" };

  // ── Products (catalog always available) ──
  if (/^\/api\/v1\/products\/recommendations/.test(path))
    return { recommendations: RECOMMENDATIONS, total: RECOMMENDATIONS.length };
  if (/^\/api\/v1\/products\/[^/]+\/apply$/.test(path))
    return { url: "https://example.com/apply", product_id: "prod-1", clicked_at: NOW };
  if (/^\/api\/v1\/products\/[^/]+$/.test(path))
    return PRODUCTS[0];
  if (/^\/api\/v1\/products$/.test(path))
    return { products: PRODUCTS, total: PRODUCTS.length };

  // ── Notifications ──
  if (/^\/api\/v1\/notifications\/unread-count$/.test(path))
    return { count: 0 };
  if (/^\/api\/v1\/notifications\/preferences$/.test(path))
    return NOTIFICATION_PREFERENCES;
  if (/^\/api\/v1\/notifications\/[^/]+\/read$/.test(path))
    return {};
  if (/^\/api\/v1\/notifications$/.test(path))
    return { notifications: EMPTY, total: 0 };

  // ── Outcomes ──
  if (/^\/api\/v1\/outcomes\/[^/]+$/.test(path))
    return {};
  if (/^\/api\/v1\/outcomes$/.test(path))
    return { items: EMPTY, total: 0 };

  // ── Gaps ──
  if (/^\/api\/v1\/gaps\/[^/]+$/.test(path))
    return {};
  if (/^\/api\/v1\/gaps$/.test(path))
    return { recommendations: EMPTY, total: 0, correlation_id: "design-mode" };

  // ── Letters ──
  if (/^\/api\/v1\/instances\/[^/]+\/letters$/.test(path))
    return { instance_id: "", letters: [], correlation_id: "design-mode" };
  if (/^\/api\/v1\/letters\/[^/]+$/.test(path))
    return {};

  // ── Simulation ──
  if (/^\/api\/v1\/simulation\/history$/.test(path))
    return { simulations: EMPTY, total: 0 };
  if (/^\/api\/v1\/simulation\/estimate$/.test(path))
    return {};

  // ── Reports ──
  if (/^\/api\/v1\/reports\/[^/]+$/.test(path))
    return {};
  if (/^\/api\/v1\/reports$/.test(path))
    return { imports: EMPTY, total: 0 };

  return undefined;
}

/**
 * Handle mock POST/PUT/PATCH mutations.
 * Called from api-client.ts when NEXT_PUBLIC_DESIGN_MODE=true.
 */
export function handleMockMutation<T>(path: string, _body?: unknown): T {
  const cleanPath = path.split("?")[0];

  // Create profile (onboarding slide 4)
  if (/^\/api\/v1\/users\/profile$/.test(cleanPath)) {
    _profileCreated = true;
    return USER_PROFILE as T;
  }

  // Create score (onboarding slide 4)
  if (/^\/api\/v1\/scores$/.test(cleanPath)) {
    _scores = [...POST_ONBOARDING_SCORES];
    return POST_ONBOARDING_SCORES[0] as T;
  }

  // Create account (onboarding slide 4)
  if (/^\/api\/v1\/accounts$/.test(cleanPath)) {
    _accounts = [...POST_ONBOARDING_ACCOUNTS];
    return POST_ONBOARDING_ACCOUNTS[0] as T;
  }

  // Upload credit report
  if (/^\/api\/v1\/reports\/upload$/.test(cleanPath)) {
    _scores = [...POST_ONBOARDING_SCORES];
    _accounts = [...POST_ONBOARDING_ACCOUNTS];
    return {
      id: `import-${crypto.randomUUID().slice(0, 8)}`,
      bureau: "equifax",
      status: "completed",
      file_name: (_body as { fileName?: string })?.fileName ?? "credit_report.pdf",
      accounts_found: 6,
      accounts_created: 4,
      accounts_updated: 2,
      scores_found: 1,
      scores_created: 1,
      error_message: null,
      parse_warnings: [],
      import_summary: null,
      created_at: NOW,
    } as T;
  }

  // Apply for product
  if (/^\/api\/v1\/products\/[^/]+\/apply$/.test(cleanPath)) {
    return { url: "https://example.com/apply", product_id: "prod-1", clicked_at: NOW } as T;
  }

  // Default: return empty object
  return {} as T;
}
