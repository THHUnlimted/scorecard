/**
 * Typed API client for the Scorecard FastAPI backend.
 * All dispute API calls go through this client — no raw fetch in components.
 * Surfaces correlation_id and error codes from the backend's consistent error format.
 *
 * Authentication: All non-public requests include an Authorization header
 * with a Clerk JWT. Call setAuthTokenProvider() once at app startup to
 * supply the async getToken function from Clerk's useAuth() hook.
 */

const API_BASE_URL =
  process.env.NEXT_PUBLIC_API_BASE_URL || "http://localhost:8000";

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

  let url = `${API_BASE_URL}${path}`;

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

    // Redirect to sign-in on authentication failure
    if (res.status === 401 && typeof window !== "undefined") {
      window.location.href = "/sign-in";
      throw new ApiError(res.status, errorBody);
    }

    throw new ApiError(res.status, errorBody);
  }

  return res.json() as Promise<T>;
}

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
        `${API_BASE_URL}/api/v1/letters/${letterId}/download/docx`,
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
        `${API_BASE_URL}/api/v1/letters/${letterId}/download/pdf`,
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
};
