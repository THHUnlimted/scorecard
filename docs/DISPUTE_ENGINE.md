# Scorecard — Dispute Engine

> Source: Technical Specification v1.0, February 2026
> Scope: Letter generation, dispute state machine, bureau gap detection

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

| Tool | Action | Purpose |
|---|---|---|
| docxtpl | KEEP | Lightweight Python docx templating |
| python-docx | ADD | Granular document structure control |
| Gotenberg | ADD | Containerized doc-to-PDF conversion, zero system dep headaches |
| CFPB letter templates | ADD | Basis for template structure rather than inventing legal format |
| ~~docassemble~~ | DROP | Full framework, redundant with FastAPI + Next.js |
| ~~WeasyPrint~~ | DROP | Painful system deps for Docker containers |

---

## 2. Dispute State Machine

### States and Transitions

| State | Trigger to Enter | Next Possible States |
|---|---|---|
| Identified | AI or user flags a disputable item | Evidence Gathering, Dismissed |
| Evidence Gathering | User begins compiling documentation | Letter Drafted, Abandoned |
| Letter Drafted | AI generates letter, user reviews | Letter Sent, Revision Requested |
| Letter Sent | User confirms sending | Awaiting Response |
| Awaiting Response | Dispatch confirmed | Response Received, Escalated (30-day timeout) |
| Response Received | Creditor/bureau responds | Resolved Success, Resolved Denied, Under Review |
| Escalated | No response after 30 days | CFPB Complaint Filed, Legal Referral |
| Resolved Success | Item removed or corrected | Cross-Bureau Check |
| Cross-Bureau Check | Successful at one bureau | New Dispute (other bureaus), Fully Resolved |

### Implementation Guidelines

- **Immutable state history:** Every transition logged with timestamp, trigger event, associated data. Append-only. Serves as audit trail and data source for timeline UI.
- **Timer management:** Celery Beat for time-based transitions. 30-day bureau response window is federal law (FCRA). Auto-transition to escalation on expiry.
- **Parallel tracking:** One tradeline may have disputes at multiple bureaus simultaneously. Track per-bureau as separate state machine instances linked to a parent dispute record. UI shows consolidated progress; backend maintains granular per-bureau state.
- **Notifications at every transition:** Each state change triggers in-app, push, and optionally email. Content must be specific: not "Your dispute was updated" but "Your Chase Loan Error dispute has been awaiting a response for 15 days. The bureau has 15 days remaining."
- **Rollback safety:** If a side effect fails (notification service down), don't commit the state change. Use DB transactions encompassing state update + all side effects, or saga pattern.

### Recommended Tools

| Tool | Action | Purpose |
|---|---|---|
| XState | KEEP | State machine visualization, frontend state, flow prototyping |
| transitions (Python) | KEEP | Backend state machine, source of truth for dispute state |
| sqlalchemy-continuum | KEEP | Model versioning, tracks all changes with previous/new values |
| pgAudit | KEEP | Database-level audit logging for compliance |
| ~~Temporal~~ | DROP | Enterprise scale, wrong for 10K users |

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

| Tool | Action | Purpose |
|---|---|---|
| Great Expectations | KEEP | Data quality expectation suites for gap detection |
| thefuzz | ADD | Fuzzy creditor name matching across bureaus |
| moov-io/metro2 | KEEP | Metro 2 format reference for normalization schema |
| pandas | ADD | Structured comparison module with domain-specific matching rules |
| ~~DataComPy~~ | DROP | Dev tool, not production comparison |
| ~~data-diff~~ | DROP | Compares DB tables across environments, not credit data |
