# CyberShield AI
### AI-Powered Cyber Resilience & Incident Response Platform
*Hackathon Proof of Concept — Problem Statement: "Enhancing Cybersecurity Resilience Using AI"*

---

## 1. Problem Statement & Background

Security teams are drowning in alerts. Traditional detection tools raise thousands of disconnected
signals — a failed login here, an unusual file access there — and analysts are left to manually piece
together whether these are related, how severe the situation is, and what to do about it. Most tooling
also treats AI as a black box: "possible attack detected," with no explanation of *why*, and no clear
separation between what's actually confirmed and what's just a model's guess.

CyberShield AI is a proof-of-concept SOC platform that addresses this directly. It correlates related
security events into a single incident, reconstructs an **evidence-backed attack story**, transparently
scores risk, and recommends a defensive response — while keeping a human analyst firmly in control of
every high-impact decision.

## 2. Proposed Solution

**Core principle: AI recommends. Human decides. The system executes only the approved, safe response.**

```
Security Events → Detection → Alert Correlation → AI Analysis → Evidence Analysis
   → Attack Story Reconstruction → Risk Scoring → Response Recommendation
   → Human Approval → Safe Response Simulation → Tamper-Evident Audit Trail
```

CyberShield AI is positioned as **a lightweight, explainable, human-controlled cyber-resilience and
incident-investigation platform** — it does **not** claim to replace enterprise SIEM/SOAR products such
as Microsoft Sentinel, Microsoft Defender, or Splunk.

## 3. Architecture

```
cybershield-ai/
├── backend/
│   ├── app/
│   │   ├── api/            REST endpoints (auth, events, alerts, incidents, ai, responses, audit, analytics, demo)
│   │   ├── models/         SQLAlchemy ORM models
│   │   ├── schemas/        Pydantic request/response schemas
│   │   ├── services/       Audit hash-chain, incident enrichment, response simulation
│   │   ├── security/       JWT auth, password hashing, RBAC
│   │   ├── detection/      Rule-based detection, correlation, risk scoring, synthetic scenarios
│   │   ├── ai/              AI service abstraction (rule-based fallback + optional Claude)
│   │   └── main.py         FastAPI app entrypoint
│   ├── tests/               Automated end-to-end test suite (pytest)
│   ├── requirements.txt
│   └── .env.example
│
├── frontend/
│   ├── src/
│   │   ├── components/     AppShell, Panel, Badges, ShieldMark, ProtectedRoute
│   │   ├── pages/           Login, Dashboard, Events, Alerts, Incidents, Incident Detail,
│   │   │                    Response Center, Audit Logs, Analytics, Settings
│   │   ├── services/        Axios API client + typed endpoint functions
│   │   ├── hooks/            useAuth (JWT session, RBAC helpers)
│   │   └── types/            Shared TypeScript types matching backend schemas
│   ├── package.json
│   └── .env.example
│
├── README.md
└── .gitignore
```

## 4. Core Workflow

1. **Security Events** are ingested (synthetic demo data, or uploaded CSV/JSON logs).
2. **Detection** flags individually suspicious events (failed logins, port scans, suspicious file/network activity).
3. **Alert Correlation** groups related alerts sharing a source IP / user / target within a rolling
   10-minute window into a single **Incident**, instead of surfacing unrelated individual alerts.
4. **Attack Story Reconstruction** deterministically stages the incident's events into a narrative
   (e.g. *Initial Authentication Anomaly → Possible Account Access → Suspicious File Activity →
   Suspicious Network Activity → Current Assessment*), with confirmed evidence attached to every stage.
5. **Risk Scoring** computes a transparent 0–100 score from observable factors (repeated auth failures,
   suspicious source, success-after-failure, file/network indicators), each with a visible point value.
6. **AI Analysis** produces a conclusion, a list of *confirmed evidence*, an *AI inference*, and a
   confidence percentage — always labeled with its source (Rule-Based or AI-Assisted) and a disclaimer
   that confidence is an estimate, not proof.
7. **Response Recommendation** proposes a defensive action (block IP / isolate device / disable account)
   with its reasoning and potential impact, always requiring human approval.
8. **Human-in-the-Loop**: an analyst approves, rejects, or requests more evidence. Separately, they record
   an independent **incident decision** (True Positive / False Positive / Needs Investigation) — rejecting
   a response does **not** automatically mark the incident a false positive.
9. **Safe Response Simulation**: approved actions are executed as clearly labeled
   `DEMO / SIMULATED RESPONSE` records. No real firewall, identity provider, or network device is ever touched.
10. **Tamper-Evident Audit Trail**: every significant action is recorded in a SHA-256 hash-chained log,
    verifiable on demand via "Verify Audit Integrity."

## 5. AI Architecture

```
AI Service
   ├── LLM Provider (Anthropic Claude — optional)
   └── Deterministic Rule-Based Fallback (always available)
```

- The application **works fully with no external AI API configured**. Attack story reconstruction, risk
  scoring, and response recommendations are always computed deterministically.
- If `ANTHROPIC_API_KEY` is set in the backend environment, incident analysis additionally attempts a
  Claude-generated narrative explanation. Any failure (missing key, network error, malformed response)
  silently and safely falls back to the rule-based result — the app never crashes or blocks on AI.
- Every analysis is labeled with its source: **"Rule-Based Analysis"** or **"AI-Assisted Analysis."**
- The system always distinguishes **CONFIRMED EVIDENCE** (facts directly present in event data) from
  **AI INFERENCE** (reasoned interpretation) and **RECOMMENDATION** (a proposed action). AI inference is
  never presented as confirmed fact.

## 6. Human-in-the-Loop Design

Two decisions are tracked **independently**:

| Incident Decision (was this a real attack?) | Response Decision (do we execute this specific action?) |
|---|---|
| True Positive | Approved |
| False Positive | Rejected |
| Needs Investigation | More Evidence Requested |

Rejecting a recommended response does not imply the incident itself was a false positive — an analyst
might reject a specific action (e.g. blocking a shared NAT IP) while still treating the incident as a
confirmed true positive requiring a different response.

## 7. Risk Scoring

| Score | Severity |
|---|---|
| 0–29 | LOW |
| 30–59 | MEDIUM |
| 60–79 | HIGH |
| 80–100 | CRITICAL |

Contributing factors (example):
```
+25 repeated authentication failures
+20 suspicious source IP
+20 successful login after failures
+15 suspicious file activity
+11 correlated network activity
```
Every factor and its point contribution is shown on the Incident Detail page — nothing is a hidden score.

## 8. Tamper-Evident Audit Trail

Each audit record's hash is computed from its own fields **and** the previous record's hash:
```
current_hash = SHA256(previous_hash | timestamp | user | event | action | metadata)
```
`GET /api/audit/verify` walks the full chain and recomputes every hash. If any record was altered after
the fact, its hash (and every hash after it) will no longer match, and verification reports
**"Audit integrity verification failed."** We deliberately call this a **tamper-evident hash-chained
audit trail** — not a claim of absolute immutability (a determined administrator with direct database
access could still rewrite the whole chain; this design detects accidental or unauthorized tampering
in the normal course of operation, not a fully adversarial insider with infrastructure access).

## 9. Technology Stack

| Layer | Technology |
|---|---|
| Frontend | React 18, TypeScript, Tailwind CSS, React Router, Recharts, Axios |
| Backend | Python, FastAPI, SQLAlchemy |
| Database | SQLite (zero-setup for a hackathon POC) |
| Auth | JWT (python-jose), bcrypt password hashing, role-based access control |
| AI | Anthropic Claude API via a service abstraction, with a deterministic rule-based fallback |

## 10. Installation

### Backend
```bash
cd backend
python -m venv venv && source venv/bin/activate   # optional but recommended
pip install -r requirements.txt
cp .env.example .env
# Edit .env if you want AI-Assisted Analysis (set ANTHROPIC_API_KEY). Leave blank to use Rule-Based only.
uvicorn app.main:app --reload --port 8000
```
The backend creates its SQLite database and seeds demo accounts automatically on first startup.

### Frontend
```bash
cd frontend
npm install
cp .env.example .env   # defaults to http://localhost:8000
npm run dev
```
Visit **http://localhost:5173**.

### Production build
```bash
cd frontend
npm run build      # outputs to frontend/dist — verified to build cleanly with zero TypeScript errors
```

## 11. Environment Variables

**backend/.env**
```
JWT_SECRET_KEY=change-this-to-a-long-random-secret-in-production
JWT_ALGORITHM=HS256
JWT_EXPIRE_MINUTES=120
DATABASE_URL=sqlite:///./cybershield.db
ALLOWED_ORIGINS=http://localhost:5173,http://127.0.0.1:5173
ANTHROPIC_API_KEY=
ANTHROPIC_MODEL=claude-sonnet-4-6
```

**frontend/.env**
```
VITE_API_BASE_URL=http://localhost:8000
```

No secrets are hardcoded anywhere in source code. CORS is restricted to an explicit allow-list
(never `allow_origins=["*"]` with credentials).

## 12. Demo Accounts

| Username | Password | Role |
|---|---|---|
| `admin` | `Admin@123` | ADMIN |
| `analyst` | `Analyst@123` | SECURITY_ANALYST |
| `viewer` | `Viewer@123` | VIEWER |

*These are DEMO ACCOUNTS seeded automatically for hackathon evaluation — rotate or remove them before
any real deployment.*

## 13. Demo Instructions (2-Minute Judge Flow)

1. **Login** as `analyst` / `Analyst@123`.
2. On the **Dashboard**, click **Load Demo Data** — generates a full synthetic scenario (normal traffic,
   a brute-force-then-success sequence, an unusual-source login, a port scan, and a multi-stage
   credential attack), then runs it through detection → correlation → AI analysis automatically.
3. Open the **Multi-Stage Credential Attack** incident from Recent Incidents.
4. Walk through the **Attack Story** — expand each stage to see linked, confirmed evidence.
5. Review the **AI Analysis** panel — conclusion, confirmed evidence, AI inference, and confidence,
   clearly labeled Rule-Based or AI-Assisted.
6. Review the **Risk Factors** breakdown backing the risk score.
7. Review the **Recommended Response** and click **Approve**.
8. Observe the response execute as a clearly labeled **DEMO / SIMULATED RESPONSE**.
9. Set an independent **Incident Decision** (e.g. True Positive).
10. Open **Audit Logs** and click **Verify Audit Integrity** — confirms the hash chain is intact.
11. (Optional) Click **Reset Demo** to clear only demo data and re-run the flow.

## 14. API Overview

| Group | Endpoints |
|---|---|
| `/api/auth` | `POST /login`, `GET /me` |
| `/api/events` | `GET /`, `POST /upload` |
| `/api/alerts` | `GET /` |
| `/api/incidents` | `GET /`, `GET /{id}`, `PUT /{id}/decision` |
| `/api/ai` | `GET /status`, `POST /analyze/{incident_id}` |
| `/api/responses` | `GET /`, `GET /incident/{id}`, `PUT /{id}/decision` |
| `/api/audit` | `GET /`, `GET /verify` |
| `/api/analytics` | `GET /` |
| `/api/demo` | `POST /load`, `POST /reset` |

Interactive OpenAPI docs are available at `http://localhost:8000/docs` once the backend is running.

## 15. Testing

An automated pytest suite (`backend/tests/test_workflow.py`) exercises the full pipeline end-to-end:
login/auth failures, RBAC enforcement, demo data generation (idempotent — repeated loads don't
duplicate), attack story + AI analysis presence and evidence typing, response approval → simulated
execution, independent incident-vs-response decisions, audit chain integrity, analytics aggregation,
demo reset scoping, and CSV log upload/ingestion (including rejection of malformed files).

```bash
cd backend
pytest -v
```
All 12 tests pass. The frontend has been verified to type-check (`tsc --noEmit`, zero errors) and
production-build (`npm run build`) cleanly, and was smoke-tested serving statically against a live
backend instance.

## 16. Security Considerations

- Passwords are hashed with bcrypt; JWTs are signed with a configurable secret and expire after a
  configurable window.
- Role-based access control is enforced server-side on every mutating endpoint (not just hidden in the UI).
- CORS uses an explicit environment-driven allow-list.
- Uploaded log files are size-limited, extension-restricted, row-capped, and malformed/unrecognized rows
  are safely skipped rather than crashing the ingestion pipeline.
- No secrets are committed to source control; both `.env.example` files document required variables.
- All "attacks" in this system are fabricated demo log entries — no real scanning, exploitation, or
  destructive network action is ever performed by any part of this codebase.

## 17. Limitations

- This is a hackathon proof of concept, not a production security product. It does not ingest real
  telemetry from firewalls, EDR agents, or cloud provider logs — only synthetic demo data or manually
  uploaded CSV/JSON files matching its schema.
- The correlation engine uses simple time-window + shared-attribute grouping, not the statistical/ML
  correlation techniques used in mature SIEM/SOAR platforms.
- Response "execution" is always simulated; no real firewall, identity provider, or endpoint integration
  exists.
- The audit trail is tamper-*evident*, not tamper-*proof* — a hash chain detects alteration of records in
  the normal course of operation, but does not defend against an attacker with direct, unrestricted
  database access.
- SQLite is used for zero-setup simplicity; a production deployment would use a managed relational
  database with proper backups and concurrent-write handling.
- Claude-based AI enrichment is optional and additive; it does not replace the deterministic detection,
  correlation, or risk-scoring logic, which always run regardless of AI availability.

## 18. Future Improvements

- Real log-source integrations (syslog, cloud provider audit logs, EDR webhooks).
- Configurable detection rules and correlation windows via the Settings page.
- Multi-tenant support and per-team RBAC scoping.
- Richer AI capabilities: natural-language incident search, AI-drafted investigation notes, and
  AI-suggested (still human-approved) correlation rules.
- WebSocket-based live incident feed instead of polling.
- Exportable incident reports (PDF) for compliance / post-incident review.

## 19. Team Contribution

*(Fill in for your hackathon submission — e.g. backend/API, frontend/UX, AI integration, testing & QA.)*

---

*Built as a hackathon Proof of Concept. Not affiliated with, and does not claim to replace, Microsoft
Sentinel, Microsoft Defender, or Splunk.*
