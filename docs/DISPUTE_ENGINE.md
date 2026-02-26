# Scorecard — Dispute Engine

> Source: Technical Specification v1.0, February 2026
> Scope: Letter generation, dispute state machine, bureau gap detection
> Last updated: 2026-02-25 (Phase 2 implementation notes added, repo initialized)

---

## Design Principle

**The AI never sends a letter directly.** Every generated letter passes through a compliance validation layer and requires explicit user approval. This is both a legal safeguard and a trust-building UX pattern.

---

## 1. Dispute Letter Generation

### Architecture: AI Generates, Code Validates

The AI receives structured context (account details, error type, supporting evidence, target recipient) and produces a draft letter. Application code then:
1. Validates against compliance rules
2. Ensures no prohibited claims
3. Formats for delivery
4. Presents to user for review before any action

### Five Letter Types

Each has distinct legal framing, tone, and required content:

| Type | Tone | Target |
|---|---|---|
| Goodwill adjustment | Conciliatory, appreciative | Creditor |
| CFPB complaint | Factual, assertive | CFPB |
| Adverse action response | Formal, rights-citing | Creditor/bureau |
| Pay-for-delete request | Professional, negotiating | Collection agency |
| Bureau dispute | Formal, FCRA-citing | TransUnion/Equifax/Experian |

### Guidelines

- **Template-guided generation:** Provide AI with canonical templates per letter type establishing structure, required sections, and legal language. AI personalizes within the framework.
- **Evidence attachment:** Users upload supporting docs (bank statements, payment confirmations, ID). AI receives metadata (type, date, relevance) only — never raw documents.
- **Legal guardrails:** AI must never generate letters that make false claims, threaten unauthorized legal action, misrepresent identity, or cite laws incorrectly. Post-generation validation scans for prohibited phrases.
- **Version history:** Store every version. Track drafted vs. actually sent. Supports dispute workflow tracking.
- **Output format:** Structured JSON with sections → frontend renders in app design language → export to PDF for mailing. No raw text blobs.

### Recommended Tools

| Tool | Action | Purpose | Status |
|---|---|---|---|
| docxtpl | KEEP | Lightweight Python docx templating | ✅ In use |
| python-docx | ADD | Granular document structure control | ✅ In use |
| Gotenberg | ADD | Containerized doc-to-PDF conversion, zero system dep headaches | ✅ In use (Docker) |
| CFPB letter templates | ADD | Basis for template structure rather than inventing legal format | ✅ Referenced |
| ~~docassemble~~ | DROP | Full framework, redundant with FastAPI + Next.js | — |
| ~~WeasyPrint~~ | DROP | Painful system deps for Docker containers | — |

### Implementation Notes (Phase 2)

**Letter generation pipeline:** Claude API receives structured context via `tool_use` → returns structured JSON sections (subject, recipient, content sections with legal citations, summary) → compliance validation gates output → structured sections stored in DB (JSONB) → frontend renders sections in-app → docxtpl generates DOCX → Gotenberg converts to PDF.

**Template limitation:** docxtpl Jinja2 loops fail with complex nested structures. Templates use variable-only substitution (flattened body text). The in-app preview shows structured sections (rich), but downloaded DOCX/PDF has simplified formatting (flattened). The letter review UI includes a note: "Downloaded letter formatting may differ from preview."

**Compliance gating:** Every letter draft has a `compliance_status` field. User-facing endpoints refuse to serve letters where `compliance_status != "COMPLIANCE_PASSED"`. This is enforced at the router level, not just the service level.

**Download endpoints:** `GET /letters/{id}/download/docx` and `/pdf` serve files with `Content-Disposition: attachment`. Both verify ownership and compliance_status before serving.

**PII encryption:** `sender_name`, `sender_address`, `recipient_address` are encrypted at rest via EncryptedString TypeDecorator (AES-256-GCM). See DATABASE.md.

---

## 2. Dispute State Machine

### States and Transitions

The spec defined 9 high-level states. The implementation expanded to **17 states with 24 transitions** to handle intermediate workflow steps and parallel bureau tracking:

| State | Trigger to Enter | Next Possible States |
|---|---|---|
| Identified | AI or user flags a disputable item | Evidence Gathering, Dismissed |
| Evidence Gathering | User begins compiling documentation | Letter Drafted, Abandoned |
| Letter Drafted | AI generates letter, user reviews | Letter Sent, Revision Requested |
| Revision Requested | User requests changes | Letter Drafted |
| Letter Sent | User confirms sending | Awaiting Response |
| Awaiting Response | Dispatch confirmed | Response Received, Escalated (30-day timeout) |
| Response Received | Creditor/bureau responds | Resolved Success, Resolved Denied, Under Review |
| Under Review | Additional review needed | Resolved Success, Resolved Denied |
| Escalated | No response after 30 days | CFPB Complaint Filed, Legal Referral |
| CFPB Complaint Filed | Escalation to CFPB | Awaiting Response |
| Legal Referral | Referred to legal | Resolved Success, Resolved Denied |
| Resolved Success | Item removed or corrected | Cross-Bureau Check |
| Resolved Denied | Dispute denied | Evidence Gathering (refile), Dismissed |
| Cross-Bureau Check | Successful at one bureau | Fully Resolved |
| Fully Resolved | All bureaus resolved | (terminal) |
| Dismissed | User dismisses | (terminal) |
| Abandoned | User abandons | (terminal) |

### Implementation Guidelines

- **Immutable state history:** Every transition logged with timestamp, trigger event, associated data. Append-only. Serves as audit trail and data source for timeline UI.
- **Timer management:** Celery Beat for time-based transitions. 30-day bureau response window is federal law (FCRA). Auto-transition to escalation on expiry.
- **Parallel tracking:** One tradeline may have disputes at multiple bureaus simultaneously. Track per-bureau as separate state machine instances linked to a parent dispute record. UI shows consolidated progress; backend maintains granular per-bureau state.
- **Notifications at every transition:** Each state change triggers in-app, push, and optionally email. Content must be specific: not "Your dispute was updated" but "Your Chase Loan Error dispute has been awaiting a response for 15 days. The bureau has 15 days remaining."
- **Rollback safety:** If a side effect fails (notification service down), don't commit the state change. Use DB transactions encompassing state update + all side effects, or saga pattern.

### Recommended Tools

| Tool | Action | Purpose | Status |
|---|---|---|---|
| XState | KEEP | State machine visualization, frontend state, flow prototyping | ⬜ Not yet used |
| transitions (Python) | KEEP | Backend state machine, source of truth for dispute state | ✅ In use |
| sqlalchemy-continuum | KEEP | Model versioning, tracks all changes with previous/new values | ✅ In use |
| pgAudit | KEEP | Database-level audit logging for compliance | ⬜ Not yet configured |
| ~~Temporal~~ | DROP | Enterprise scale, wrong for 10K users | — |

### Implementation Notes (Phase 2)

**State machine library:** `transitions` Python library. Model initialization on `DisputeInstance` with `initial` state from DB. 24 transition definitions with `before`/`after` callbacks for audit logging and side effects.

**Hook system:** Extensible via `register_transition_hook(from_state, to_state, callback)`. Callback signature: `callback(instance, db, metadata)`. Used by gap detection to trigger cross-bureau check on `resolved_success → cross_bureau_check`.

**FCRA timer:** Celery Beat scheduled task checks daily for dispute instances in `awaiting_response` state where `response_due_at` has passed. Auto-transitions to `escalated`. Duplicate escalation prevented by state check.

**Hook failure resilience:** If a hook (e.g., gap detection Celery dispatch) fails, the transition still commits. Hook failure is logged. This prevents a downstream service failure from blocking the dispute workflow.

---

## 3. Bureau Gap Detection

When a dispute succeeds at one bureau, it does not automatically carry to the other two. This system monitors outcomes and triggers follow-up disputes.

### Guidelines

- **Cross-reference on resolution:** When any dispute reaches Resolved Success, immediately query for the same tradeline at the other two bureaus. Flag gaps and recommend filing.
- **Tradeline normalization:** Same account appears differently across bureaus (different account number formats, different creditor names, different balance dates). Build normalization with fuzzy matching on creditor name, account number suffix, and balance range.
- **Gap scoring:** Not all gaps worth pursuing. Assign priority based on potential score impact and user's stated goals (e.g., mortgage application uses specific bureau pulls).
- **Automated pre-filling:** On gap detection, pre-populate new dispute with evidence and letter content from the successful dispute, adapted for the new bureau's requirements.
- **Regulatory awareness:** Bureaus have slightly different dispute processes and response obligations. Encode these differences.

### Recommended Tools

| Tool | Action | Purpose | Status |
|---|---|---|---|
| Great Expectations | KEEP | Data quality expectation suites for gap detection | ✅ In use (3.12 only) |
| thefuzz | ADD | Fuzzy creditor name matching across bureaus | ✅ In use (threshold 85) |
| moov-io/metro2 | KEEP | Metro 2 format reference for normalization schema | ⬜ Reference only |
| pandas | ADD | Structured comparison module with domain-specific matching rules | ⬜ Not yet needed |
| ~~DataComPy~~ | DROP | Dev tool, not production comparison | — |
| ~~data-diff~~ | DROP | Compares DB tables across environments, not credit data | — |

### Implementation Notes (Phase 2)

**Trigger:** Hook on `resolved_success → cross_bureau_check` dispatches a Celery task for gap detection. Async — does not block the transition.

**Tradeline normalization:** `TradelineNormalizer` class produces canonical matching keys. Uses `thefuzz.fuzz.token_sort_ratio` with configurable threshold (default 85) for creditor name matching. Also matches on account number suffix and balance range.

**Great Expectations:** Validation suites verify tradeline presence across bureaus and balance consistency. GE 0.18.22 works on Python 3.12 but NOT on 3.14 (uses removed `ast.Str`). Manual fallback validation runs when GE is unavailable. Both paths produce the same `SuiteValidationResult` output.

**Gap recommendations:** Stored in `gap_recommendations` table with RLS. Includes match_score, priority, gap_type, source bureau, target bureau. Dismissable by user. Pre-fill creates a new dispute instance with cloned evidence metadata and adapted letter content.

**Zero-balance exclusion:** Tradelines with $0 balance are excluded from balance-mismatch gap detection. This prevents false positives from paid-off accounts but means bureau reporting lag (one bureau shows $0, another still shows a balance) will not generate a gap recommendation. Documented in `app/services/gap_detection.py`.
