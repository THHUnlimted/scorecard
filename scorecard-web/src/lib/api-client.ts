/**
 * Typed API client for the Scorecard FastAPI backend.
 * All dispute API calls go through this client — no raw fetch in components.
 * Surfaces correlation_id and error codes from the backend's consistent error format.
 *
 * Authentication: All non-public requests include an Authorization header
 * with a Clerk JWT. Call setAuthTokenProvider() once at app startup to
 * supply the async getToken function from Clerk's useAuth() hook.
 */

// ─── Design mode mock intercept ──────────────────────────────
// The design-mode/ directory is gitignored (local-only dev tool).
// TS2307 is suppressed below because the module only exists locally.
// In production builds the webpack alias in next.config.mjs resolves
// the import to an empty module; the if-block is also dead-code-eliminated
// when NEXT_PUBLIC_DESIGN_MODE is unset.
const _isDesignMode = process.env.NEXT_PUBLIC_DESIGN_MODE === "true";
interface DesignMocks {
  getMockResponse<T>(path: string): T;
  handleMockMutation<T>(path: string, body: unknown): T;
}
let _designMocks: DesignMocks | null = null;
if (_isDesignMode && typeof window !== "undefined") {
  // eslint-disable-next-line @typescript-eslint/ban-ts-comment
  // @ts-ignore — design-mode directory is gitignored; only exists locally
  import("./design-mode/mock-data").then((m: DesignMocks) => {
    _designMocks = m;
  });
}

function getApiBaseUrl(): string {
  const url = process.env.NEXT_PUBLIC_API_BASE_URL;
  if (!url) {
    throw new Error(
      "NEXT_PUBLIC_API_BASE_URL is not configured. " +
      "Copy .env.local.example to .env.local for local development."
    );
  }
  return url;
}

// ─── Auth token provider ───────────────────────────────────────

/** Async function that returns a Clerk session JWT (or null). */
type AuthTokenProvider = () => Promise<string | null>;

let _getAuthToken: AuthTokenProvider | null = null;

/**
 * Register the Clerk getToken function so every request includes
 * an Authorization header automatically.
 *
 * Call once from a top-level provider/layout:
 *   const { getToken } = useAuth();
 *   setAuthTokenProvider(getToken);
 */
export function setAuthTokenProvider(provider: AuthTokenProvider): void {
  _getAuthToken = provider;
}

// ─── Error types ────────────────────────────────────────────────

export interface ApiErrorBody {
  error_code: string;
  message: string;
  correlation_id: string;
  detail?: Record<string, unknown>;
}

export class ApiError extends Error {
  readonly status: number;
  readonly errorCode: string;
  readonly correlationId: string;
  readonly detail?: Record<string, unknown>;

  constructor(status: number, body: ApiErrorBody) {
    super(body.message);
    this.name = "ApiError";
    this.status = status;
    this.errorCode = body.error_code;
    this.correlationId = body.correlation_id;
    this.detail = body.detail;
  }
}

// ─── Shared error handling ───────────────────────────────────────

async function _handleErrorResponse(res: Response): Promise<never> {
  let errorBody: ApiErrorBody;
  try {
    errorBody = await res.json();
  } catch {
    errorBody = {
      error_code: "UNKNOWN_ERROR",
      message: `Request failed with status ${res.status}`,
      correlation_id: "unknown",
    };
  }

  if (res.status === 401 && typeof window !== "undefined") {
    window.location.href = "/sign-in";
  }

  throw new ApiError(res.status, errorBody);
}

// ─── Request helper ─────────────────────────────────────────────

interface RequestOptions {
  method?: "GET" | "POST" | "PATCH" | "PUT" | "DELETE";
  body?: unknown;
  headers?: Record<string, string>;
  /** Query params appended to URL */
  params?: Record<string, string | undefined>;
  /** Skip automatic auth header (for public endpoints) */
  skipAuth?: boolean;
}

async function request<T>(path: string, options: RequestOptions = {}): Promise<T> {
  const { method = "GET", body, headers = {}, params, skipAuth = false } = options;

  // Design mode: return mock data without hitting backend
  if (_isDesignMode && _designMocks) {
    if (method === "GET") {
      return _designMocks.getMockResponse<T>(path);
    }
    return _designMocks.handleMockMutation<T>(path, body);
  }

  let url = `${getApiBaseUrl()}${path}`;

  if (params) {
    const searchParams = new URLSearchParams();
    for (const [key, value] of Object.entries(params)) {
      if (value !== undefined) {
        searchParams.set(key, value);
      }
    }
    const qs = searchParams.toString();
    if (qs) url += `?${qs}`;
  }

  const finalHeaders: Record<string, string> = {
    "Content-Type": "application/json",
    ...headers,
  };

  // Attach Clerk JWT unless this is a public endpoint
  if (!skipAuth && _getAuthToken) {
    const token = await _getAuthToken();
    if (token) {
      finalHeaders["Authorization"] = `Bearer ${token}`;
    }
  }

  const res = await fetch(url, {
    method,
    headers: finalHeaders,
    body: body ? JSON.stringify(body) : undefined,
  });

  if (!res.ok) {
    await _handleErrorResponse(res);
  }

  return res.json() as Promise<T>;
}

// ─── File upload helper ─────────────────────────────────────────

async function uploadFile<T>(path: string, file: File): Promise<T> {
  // Design mode: return mock upload response
  if (_isDesignMode && _designMocks) {
    return _designMocks.handleMockMutation<T>(path, { fileName: file.name });
  }

  const url = `${getApiBaseUrl()}${path}`;
  const formData = new FormData();
  formData.append("file", file);

  const headers: Record<string, string> = {};
  if (_getAuthToken) {
    const token = await _getAuthToken();
    if (token) headers["Authorization"] = `Bearer ${token}`;
  }
  // Do NOT set Content-Type — browser sets multipart boundary automatically

  const res = await fetch(url, {
    method: "POST",
    headers,
    body: formData,
  });

  if (!res.ok) {
    await _handleErrorResponse(res);
  }

  return res.json() as Promise<T>;
}

import type {
  Bureau,
  ScoringModel,
  ScoreSource,
  AccountType,
  PaymentStatus,
  ProductType,
  ProductCategory,
  DataConfidence,
  GoalType,
  PathStrategy,
  PathStatus,
  StepStatus,
  OutcomeStatus,
  NotificationType,
  NotificationChannel,
  DeliveryStatus,
  ImportStatus,
} from "./enums";

// ─── Type definitions matching backend Pydantic schemas ─────────

export interface LetterSection {
  section_name: string;
  content: string;
}

export interface RecipientInfo {
  name: string;
  department?: string | null;
  address?: string | null;
}

export interface EvidenceMetadata {
  evidence_type: string;
  date?: string | null;
  description: string;
}

export interface DisputeLetterDraft {
  letter_type: string;
  subject_line: string;
  sections: LetterSection[];
  recipient_info: RecipientInfo;
  legal_citations: string[];
  summary: string;
  compliance_status: "unvalidated" | "passed" | "failed";
}

export interface DisputeLetterRequest {
  letter_type: string;
  bureau: string;
  creditor_name: string;
  account_number_last4?: string | null;
  error_type: string;
  error_description: string;
  evidence_metadata: EvidenceMetadata[];
  user_name: string;
  user_address?: string | null;
  additional_context?: string | null;
  correlation_id: string;
}

export interface LetterDetailResponse {
  letter_id: string;
  instance_id: string;
  letter_type: string;
  version: number;
  status: string;
  content: Record<string, unknown> | null;
  docx_path: string | null;
  pdf_path: string | null;
  created_at: string;
  correlation_id: string;
}

export interface LetterVersionListResponse {
  instance_id: string;
  letters: LetterDetailResponse[];
  correlation_id: string;
}

export interface DisputeInstanceResponse {
  instance_id: string;
  dispute_id: string;
  bureau: string;
  current_state: string;
  allowed_triggers: string[];
  response_due_at: string | null;
  correlation_id: string;
}

export interface TransitionRecord {
  id: string;
  from_state: string;
  to_state: string;
  trigger: string;
  actor_type: string;
  actor_id: string;
  metadata: Record<string, unknown> | null;
  created_at: string | null;
}

export interface TransitionHistoryResponse {
  instance_id: string;
  transitions: TransitionRecord[];
  correlation_id: string;
}

export interface TransitionRequest {
  trigger: string;
  actor_type: string;
  metadata?: Record<string, unknown> | null;
  correlation_id: string;
}

export interface TransitionResponse {
  instance_id: string;
  from_state: string;
  to_state: string;
  trigger: string;
  current_state: string;
  allowed_triggers: string[];
  response_due_at: string | null;
  transition_id: string;
  correlation_id: string;
}

export interface GapRecommendation {
  id: string;
  source_instance_id: string;
  source_bureau: string;
  target_bureau: string;
  creditor_name: string;
  account_number_suffix: string | null;
  gap_type: string;
  match_score: number;
  priority_score: number;
  status: string;
  prefilled_instance_id: string | null;
  metadata: Record<string, unknown> | null;
  created_at: string | null;
  correlation_id: string;
}

export interface GapRecommendationListResponse {
  recommendations: GapRecommendation[];
  total: number;
  correlation_id: string;
}

export interface PreFillRequest {
  gap_recommendation_id: string;
  correlation_id?: string | null;
}

export interface PreFillResponse {
  dispute_id: string;
  instance_id: string;
  bureau: string;
  creditor_name: string;
  cloned_evidence_count: number;
  source_gap_id: string;
  correlation_id: string | null;
}

export interface ComplianceResult {
  passed: boolean;
  violations: string[];
}

export interface ComplianceValidationResponse {
  draft: DisputeLetterDraft;
  compliance_result: ComplianceResult;
  correlation_id: string;
}

export interface LetterRenderResponse {
  letter_id: string;
  version: number;
  letter_type: string;
  status: string;
  docx_path: string;
  pdf_path: string | null;
  correlation_id: string;
}

export interface LetterExportPdfResponse {
  letter_id: string;
  pdf_path: string;
  correlation_id: string;
}

// ─── Dispute list types (composite for UI) ──────────────────────

export interface DisputeListItem {
  instance_id: string;
  dispute_id: string;
  bureau: string;
  current_state: string;
  creditor_name?: string;
  error_type?: string;
  response_due_at: string | null;
  created_at?: string;
}

export interface DisputeListResponse {
  disputes: DisputeListItem[];
  total: number;
  correlation_id: string;
}

// ─── Phase 3 type definitions ───────────────────────────────────

// Users
export interface UserProfileCreate {
  email?: string | null;
  display_name?: string | null;
  available_cash?: number | null;
  monthly_income?: number | null;
  preferences?: Record<string, unknown> | null;
}

export interface UserProfileResponse {
  user_id: string;
  email: string | null;
  display_name: string | null;
  available_cash: number | null;
  monthly_income: number | null;
  preferences: Record<string, unknown> | null;
  created_at: string;
  updated_at: string;
}

// Accounts
export interface AccountCreate {
  creditor_name: string;
  account_type: AccountType;
  account_number_last4?: string | null;
  current_balance?: number | null;
  credit_limit?: number | null;
  monthly_payment?: number | null;
  payment_status?: PaymentStatus | null;
  date_opened?: string | null;
  date_closed?: string | null;
  last_payment_date?: string | null;
  late_payments_30?: number;
  late_payments_60?: number;
  late_payments_90?: number;
  is_authorized_user?: boolean;
  bureau?: Bureau | null;
}

export interface AccountUpdate {
  creditor_name?: string | null;
  account_type?: AccountType | null;
  account_number_last4?: string | null;
  current_balance?: number | null;
  credit_limit?: number | null;
  monthly_payment?: number | null;
  payment_status?: PaymentStatus | null;
  date_opened?: string | null;
  date_closed?: string | null;
  last_payment_date?: string | null;
  late_payments_30?: number | null;
  late_payments_60?: number | null;
  late_payments_90?: number | null;
  is_authorized_user?: boolean | null;
  bureau?: Bureau | null;
}

export interface AccountResponse {
  id: string;
  user_id: string;
  creditor_name: string;
  account_type: AccountType;
  account_number_last4: string | null;
  current_balance: number | null;
  credit_limit: number | null;
  monthly_payment: number | null;
  payment_status: PaymentStatus | null;
  date_opened: string | null;
  date_closed: string | null;
  last_payment_date: string | null;
  late_payments_30: number;
  late_payments_60: number;
  late_payments_90: number;
  is_authorized_user: boolean;
  bureau: Bureau | null;
  created_at: string;
  updated_at: string;
}

export interface AccountListResponse {
  accounts: AccountResponse[];
  total: number;
}

// Scores
export interface ScoreCreate {
  bureau: Bureau;
  scoring_model: ScoringModel;
  score_value: number;
  source: ScoreSource;
  score_date?: string | null;
}

export interface ScoreResponse {
  id: string;
  user_id: string;
  bureau: Bureau;
  scoring_model: ScoringModel;
  score_value: number;
  source: ScoreSource;
  score_date: string | null;
  created_at: string;
}

export interface ScoreListResponse {
  scores: ScoreResponse[];
  total: number;
}

export interface LatestScoreResponse {
  scores: ScoreResponse[];
  total: number;
}

// Simulation
export interface SimulationRequest {
  action_type: string;
  action_params: Record<string, unknown>;
}

export interface ScoreRange {
  scoring_model: string;
  current_score: number;
  estimated_low: number;
  estimated_high: number;
  change_low: number;
  change_high: number;
}

export interface SimulationResult {
  simulation_id: string;
  action_type: string;
  action_params: Record<string, unknown>;
  score_ranges: ScoreRange[];
  explanation_text: string | null;
  disclaimer_text: string;
  compliance_status: string;
  confidence_level: string;
  factors: string[];
  created_at: string;
}

export interface SimulationHistoryResponse {
  simulations: SimulationResult[];
  total: number;
}

// Paths
export interface FinancialConstraints {
  available_cash: number;
  monthly_income: number;
  max_monthly_payment: number;
  willing_to_open_new_accounts?: boolean;
  willing_to_take_on_debt?: boolean;
}

export interface PathGenerateRequest {
  goal_type: GoalType;
  financial_constraints: FinancialConstraints;
}

export interface StepResponse {
  id: string;
  path_id: string;
  step_order: number;
  title: string;
  description: string;
  action_type: string;
  action_params: Record<string, unknown> | null;
  estimated_duration_days: number;
  estimated_score_impact_low: number;
  estimated_score_impact_high: number;
  depends_on: string[] | null;
  status: StepStatus;
  verification_type: string | null;
  verification_notes: string | null;
  completed_at: string | null;
  compliance_status: string;
  created_at: string;
}

export interface StepStatusUpdate {
  status: StepStatus;
  verification_notes?: string | null;
}

export interface PathResponse {
  id: string;
  user_id: string;
  goal_type: GoalType;
  strategy: PathStrategy;
  title: string;
  description: string;
  estimated_timeline_days: number;
  estimated_score_impact_low: number;
  estimated_score_impact_high: number;
  tradeoffs: string | null;
  status: PathStatus;
  financial_constraints: Record<string, unknown> | null;
  compliance_status: string;
  ai_model_used: string | null;
  ai_cost_estimate: number | null;
  generation_group_id: string;
  steps: StepResponse[];
  created_at: string;
}

export interface PathListResponse {
  paths: PathResponse[];
  total: number;
}

export interface PathGenerateResponse {
  paths: PathResponse[];
  generation_group_id: string;
  total: number;
}

export interface StepListResponse {
  steps: StepResponse[];
  total: number;
}

export interface StepCompleteRequest {
  verification_notes?: string | null;
}

export interface StepFailRequest {
  reason?: string | null;
}

export interface ContingencyOption {
  id: string;
  title: string;
  description: string | null;
}

export interface StepFailResponse {
  step: StepResponse;
  contingencies: ContingencyOption[] | null;
}

export interface ContingencyRequest {
  contingency_id: string;
}

export interface PathProgressResponse {
  total_steps: number;
  completed: number;
  in_progress: number;
  failed: number;
  skipped: number;
  locked: number;
  available: number;
  pending: number;
  percent_complete: number;
}

// Recalculations
export interface RecalculationResponse {
  id: string;
  user_id: string;
  trigger_type: string;
  trigger_data: Record<string, unknown> | null;
  old_path_id: string | null;
  new_path_id: string | null;
  diff_summary: Record<string, unknown> | null;
  status: string;
  error_message: string | null;
  created_at: string;
}

export interface RecalculationListResponse {
  recalculations: RecalculationResponse[];
  total: number;
}

export interface ManualRecalculateResponse {
  recalculation_id: string;
  status: string;
  message: string;
}

// ─── Diagnostic type definitions ─────────────────────────────────

export interface SpecificItemResponse {
  account_id: string | null;
  creditor_name: string;
  description: string;
  impact_estimate_low: number;
  impact_estimate_high: number;
  recommended_action: string;
}

export interface FactorAssessmentResponse {
  factor_name: string;
  weight: number;
  status: string;
  contribution_estimate_low: number;
  contribution_estimate_high: number;
  specific_items: SpecificItemResponse[];
  remediation_estimate_low: number;
  remediation_estimate_high: number;
  recommended_action: string;
  statistical_framing: string;
  data_source: string;
}

export interface DiagnosticReportResponse {
  user_id: string;
  factors: FactorAssessmentResponse[];
  primary_drag_factor: string;
  overall_score_potential: number;
  ranked_actions: string[];
  generated_at: string;
  expires_at: string | null;
}

export interface DiagnosticHistoryResponse {
  id: string;
  generated_at: string;
  primary_drag_factor: string;
  overall_score_potential: number | null;
  factor_statuses: Record<string, string>;
}

export type DiagnosticRefreshResponse = DiagnosticReportResponse;

// ─── Recommendation type definitions ─────────────────────────────

export interface CriterionResult {
  criterion: string;
  product_threshold: number | null;
  user_value: number | null;
  status: string;
  margin: number | null;
}

export interface SpecialRequirementResult {
  requirement_key: string;
  status: string;
  description: string;
  detail: string | null;
}

export interface ProductRecommendation {
  product: ProductResponse;
  likelihood: number;
  badge: string;
  score_used: number | null;
  scoring_model_used: string | null;
  was_fallback: boolean;
  criteria_breakdown: CriterionResult[];
  special_requirements: SpecialRequirementResult[];
  disqualifying_factors: string[];
}

export interface RecommendationListResponse {
  recommendations: ProductRecommendation[];
  total: number;
}

export interface RecommendationFilters {
  category?: string;
  issuer?: string;
  page?: number;
  per_page?: number;
}

export interface ApplyResponse {
  url: string;
  product_id: string;
  clicked_at: string;
}

// ─── Product type definitions ────────────────────────────────────

export interface ProductResponse {
  id: string;
  issuer: string;
  product_name: string;
  product_type: ProductType;
  category: ProductCategory;
  data_confidence: DataConfidence;
  preferred_scoring_model: ScoringModel | null;
  preferred_bureau: Bureau | null;
  min_fico_score: number | null;
  min_income: number | null;
  max_utilization: number | null;
  max_dti: number | null;
  min_account_age_months: number | null;
  max_inquiries_12mo: number | null;
  special_requirements: Record<string, unknown> | null;
  annual_fee: number;
  signup_bonus_description: string | null;
  is_active: boolean;
  last_verified_at: string | null;
  created_at: string;
  updated_at: string;
}

export interface ProductListResponse {
  products: ProductResponse[];
  total: number;
}

export interface ProductFilters {
  issuer?: string;
  category?: string;
  product_type?: string;
  min_score?: number;
  limit?: number;
  offset?: number;
}

// ─── Outcome type definitions ────────────────────────────────────

export interface OutcomeCreateRequest {
  product_id: string;
  outcome?: OutcomeStatus;
  credit_line_amount?: number | null;
  denial_reason?: string | null;
}

export interface OutcomeUpdateRequest {
  outcome?: OutcomeStatus | null;
  credit_line_amount?: number | null;
  denial_reason?: string | null;
}

export interface OutcomeResponse {
  id: string;
  user_id: string;
  product_id: string;
  outcome: OutcomeStatus;
  reported_at: string;
  credit_line_amount: number | null;
  denial_reason: string | null;
  diagnostic_snapshot_id: string | null;
  created_at: string;
  updated_at: string;
}

export interface OutcomeListResponse {
  items: OutcomeResponse[];
  total: number;
}

// ─── Notification type definitions ───────────────────────────────

export interface NotificationResponse {
  id: string;
  notification_type: NotificationType;
  channel: NotificationChannel;
  title: string;
  body: string;
  delivery_status: DeliveryStatus;
  delivered_at: string | null;
  read_at: string | null;
  metadata: Record<string, unknown> | null;
  created_at: string;
}

export interface NotificationListResponse {
  notifications: NotificationResponse[];
  total: number;
}

export interface UnreadCountResponse {
  count: number;
}

export interface NotificationFilters {
  notification_type?: string;
  status?: string;
  limit?: number;
  offset?: number;
}

export interface NotificationPreferenceResponse {
  notification_type: NotificationType;
  channel: NotificationChannel;
  enabled: boolean;
}

export interface PreferenceItem {
  notification_type: NotificationType;
  channel: NotificationChannel;
  enabled: boolean;
}

export interface NotificationPreferencesUpdateRequest {
  preferences: PreferenceItem[];
}

// ─── Report import type definitions ──────────────────────────────

export interface ReportImportResponse {
  id: string;
  bureau: Bureau | null;
  status: ImportStatus;
  file_name: string;
  accounts_found: number;
  accounts_created: number;
  accounts_updated: number;
  scores_found: number;
  scores_created: number;
  error_message: string | null;
  parse_warnings: string[];
  import_summary: Record<string, unknown> | null;
  created_at: string;
}

export interface ReportImportListResponse {
  imports: ReportImportResponse[];
  total: number;
}

// ─── API methods ────────────────────────────────────────────────

export const api = {
  // ── Health ──
  health: () =>
    request<{ status: string; correlation_id: string; version: string }>(
      "/api/v1/health",
      { skipAuth: true },
    ),

  // ── Disputes ──
  disputes: {
    list: () =>
      request<DisputeListResponse>("/api/v1/disputes"),

    getState: (instanceId: string) =>
      request<DisputeInstanceResponse>(`/api/v1/disputes/${instanceId}/state`),

    transition: (instanceId: string, data: TransitionRequest) =>
      request<TransitionResponse>(`/api/v1/disputes/${instanceId}/transition`, {
        method: "POST",
        body: data,
      }),

    getHistory: (instanceId: string) =>
      request<TransitionHistoryResponse>(`/api/v1/disputes/${instanceId}/history`),
  },

  // ── Letters ──
  letters: {
    getDetail: (letterId: string) =>
      request<LetterDetailResponse>(`/api/v1/letters/${letterId}`),

    listVersions: (instanceId: string) =>
      request<LetterVersionListResponse>(`/api/v1/instances/${instanceId}/letters`),

    validate: (draft: DisputeLetterDraft, correlationId: string) =>
      request<ComplianceValidationResponse>("/api/v1/letters/validate", {
        method: "POST",
        body: { draft, correlation_id: correlationId },
      }),

    render: (data: {
      instance_id: string;
      draft: DisputeLetterDraft;
      request_context: DisputeLetterRequest;
      correlation_id: string;
    }) =>
      request<LetterRenderResponse>("/api/v1/letters/render", {
        method: "POST",
        body: data,
      }),

    exportPdf: (letterId: string, correlationId: string) =>
      request<LetterExportPdfResponse>(`/api/v1/letters/${letterId}/export-pdf`, {
        method: "POST",
        body: { correlation_id: correlationId },
      }),

    /** Download DOCX file — returns an authenticated URL */
    downloadDocx: async (letterId: string): Promise<Blob> => {
      const headers: Record<string, string> = {};
      if (_getAuthToken) {
        const token = await _getAuthToken();
        if (token) headers["Authorization"] = `Bearer ${token}`;
      }
      const res = await fetch(
        `${getApiBaseUrl()}/api/v1/letters/${letterId}/download/docx`,
        { headers },
      );
      if (!res.ok) throw new ApiError(res.status, await res.json());
      return res.blob();
    },

    /** Download PDF file — returns an authenticated Blob */
    downloadPdf: async (letterId: string): Promise<Blob> => {
      const headers: Record<string, string> = {};
      if (_getAuthToken) {
        const token = await _getAuthToken();
        if (token) headers["Authorization"] = `Bearer ${token}`;
      }
      const res = await fetch(
        `${getApiBaseUrl()}/api/v1/letters/${letterId}/download/pdf`,
        { headers },
      );
      if (!res.ok) throw new ApiError(res.status, await res.json());
      return res.blob();
    },
  },

  // ── Gap recommendations ──
  gaps: {
    list: (status?: string) =>
      request<GapRecommendationListResponse>("/api/v1/gaps", {
        params: { status },
      }),

    getDetail: (gapId: string) =>
      request<GapRecommendation>(`/api/v1/gaps/${gapId}`),

    prefill: (data: PreFillRequest) =>
      request<PreFillResponse>("/api/v1/gaps/prefill", {
        method: "POST",
        body: data,
      }),

    dismiss: (gapId: string) =>
      request<GapRecommendation>(`/api/v1/gaps/${gapId}/dismiss`, {
        method: "PATCH",
      }),
  },

  // ── Users ──
  users: {
    createProfile: (data: UserProfileCreate) =>
      request<UserProfileResponse>("/api/v1/users/profile", {
        method: "POST",
        body: data,
      }),

    getProfile: () =>
      request<UserProfileResponse>("/api/v1/users/profile"),
  },

  // ── Accounts ──
  accounts: {
    create: (data: AccountCreate) =>
      request<AccountResponse>("/api/v1/accounts", {
        method: "POST",
        body: data,
      }),

    list: () =>
      request<AccountListResponse>("/api/v1/accounts"),

    update: (accountId: string, data: AccountUpdate) =>
      request<AccountResponse>(`/api/v1/accounts/${accountId}`, {
        method: "PUT",
        body: data,
      }),
  },

  // ── Scores ──
  scores: {
    create: (data: ScoreCreate) =>
      request<ScoreResponse>("/api/v1/scores", {
        method: "POST",
        body: data,
      }),

    list: () =>
      request<ScoreListResponse>("/api/v1/scores"),

    latest: () =>
      request<LatestScoreResponse>("/api/v1/scores/latest"),
  },

  // ── Simulation ──
  simulation: {
    estimate: (data: SimulationRequest) =>
      request<SimulationResult>("/api/v1/simulation/estimate", {
        method: "POST",
        body: data,
      }),

    history: () =>
      request<SimulationHistoryResponse>("/api/v1/simulation/history"),
  },

  // ── Paths ──
  paths: {
    generate: (data: PathGenerateRequest) =>
      request<PathGenerateResponse>("/api/v1/paths/generate", {
        method: "POST",
        body: data,
      }),

    list: (status?: string, goalType?: string) =>
      request<PathListResponse>("/api/v1/paths", {
        params: { status, goal_type: goalType },
      }),

    getDetail: (pathId: string) =>
      request<PathResponse>(`/api/v1/paths/${pathId}`),

    getSteps: (pathId: string) =>
      request<StepListResponse>(`/api/v1/paths/${pathId}/steps`),

    updateStep: (pathId: string, stepId: string, data: StepStatusUpdate) =>
      request<StepResponse>(`/api/v1/paths/${pathId}/steps/${stepId}`, {
        method: "PATCH",
        body: data,
      }),

    startStep: (pathId: string, stepId: string) =>
      request<StepResponse>(`/api/v1/paths/${pathId}/steps/${stepId}/start`, {
        method: "POST",
      }),

    completeStep: (pathId: string, stepId: string, data?: StepCompleteRequest) =>
      request<StepResponse>(`/api/v1/paths/${pathId}/steps/${stepId}/complete`, {
        method: "POST",
        body: data,
      }),

    failStep: (pathId: string, stepId: string, data?: StepFailRequest) =>
      request<StepFailResponse>(`/api/v1/paths/${pathId}/steps/${stepId}/fail`, {
        method: "POST",
        body: data,
      }),

    getProgress: (pathId: string) =>
      request<PathProgressResponse>(`/api/v1/paths/${pathId}/progress`),

    applyContingency: (pathId: string, stepId: string, data: ContingencyRequest) =>
      request<StepListResponse>(`/api/v1/paths/${pathId}/steps/${stepId}/contingency`, {
        method: "POST",
        body: data,
      }),
  },

  // ── Recalculations ──
  recalculations: {
    list: (triggerType?: string, status?: string) =>
      request<RecalculationListResponse>("/api/v1/paths/recalculations", {
        params: { trigger_type: triggerType, status },
      }),

    getDetail: (id: string) =>
      request<RecalculationResponse>(`/api/v1/paths/recalculations/${id}`),

    trigger: () =>
      request<ManualRecalculateResponse>("/api/v1/paths/recalculate", {
        method: "POST",
      }),
  },

  // ── Diagnostic ──
  diagnostic: {
    get: () =>
      request<DiagnosticReportResponse>("/api/v1/diagnostic"),

    history: (limit?: number, offset?: number) =>
      request<DiagnosticHistoryResponse[]>("/api/v1/diagnostic/history", {
        params: {
          limit: limit?.toString(),
          offset: offset?.toString(),
        },
      }),

    refresh: () =>
      request<DiagnosticRefreshResponse>("/api/v1/diagnostic/refresh", {
        method: "POST",
      }),
  },

  // ── Products ──
  products: {
    list: (filters?: ProductFilters) =>
      request<ProductListResponse>("/api/v1/products", {
        params: filters
          ? {
              issuer: filters.issuer,
              category: filters.category,
              product_type: filters.product_type,
              min_score: filters.min_score?.toString(),
              limit: filters.limit?.toString(),
              offset: filters.offset?.toString(),
            }
          : undefined,
        skipAuth: true,
      }),

    getDetail: (id: string) =>
      request<ProductResponse>(`/api/v1/products/${id}`),

    recommendations: (filters?: RecommendationFilters) =>
      request<RecommendationListResponse>("/api/v1/products/recommendations", {
        params: filters
          ? {
              category: filters.category,
              issuer: filters.issuer,
              page: filters.page?.toString(),
              per_page: filters.per_page?.toString(),
            }
          : undefined,
      }),

    apply: (productId: string) =>
      request<ApplyResponse>(`/api/v1/products/${productId}/apply`, {
        method: "POST",
      }),
  },

  // ── Outcomes ──
  outcomes: {
    create: (data: OutcomeCreateRequest) =>
      request<OutcomeResponse>("/api/v1/outcomes", {
        method: "POST",
        body: data,
      }),

    list: (limit?: number, offset?: number) =>
      request<OutcomeListResponse>("/api/v1/outcomes", {
        params: {
          limit: limit?.toString(),
          offset: offset?.toString(),
        },
      }),

    get: (id: string) =>
      request<OutcomeResponse>(`/api/v1/outcomes/${id}`),

    update: (id: string, data: OutcomeUpdateRequest) =>
      request<OutcomeResponse>(`/api/v1/outcomes/${id}`, {
        method: "PATCH",
        body: data,
      }),
  },

  // ── Notifications ──
  notifications: {
    list: (filters?: NotificationFilters) =>
      request<NotificationListResponse>("/api/v1/notifications", {
        params: filters
          ? {
              notification_type: filters.notification_type,
              status: filters.status,
              limit: filters.limit?.toString(),
              offset: filters.offset?.toString(),
            }
          : undefined,
      }),

    unreadCount: () =>
      request<UnreadCountResponse>("/api/v1/notifications/unread-count"),

    markRead: (id: string) =>
      request<NotificationResponse>(`/api/v1/notifications/${id}/read`, {
        method: "PATCH",
      }),

    getPreferences: () =>
      request<NotificationPreferenceResponse[]>(
        "/api/v1/notifications/preferences"
      ),

    updatePreferences: (data: NotificationPreferencesUpdateRequest) =>
      request<NotificationPreferenceResponse[]>(
        "/api/v1/notifications/preferences",
        { method: "PUT", body: data }
      ),
  },

  // ── Report Imports ──
  reports: {
    upload: (file: File) =>
      uploadFile<ReportImportResponse>("/api/v1/reports/upload", file),

    list: () =>
      request<ReportImportListResponse>("/api/v1/reports"),

    getDetail: (id: string) =>
      request<ReportImportResponse>(`/api/v1/reports/${id}`),
  },
};
