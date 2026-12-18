# Security Audit Report (`docs/SECURITY_AUDIT.md`)

**Audit Date (UTC)**: `2026-12-18`  
**Methodology**: Static source scanning (`scripts/security_check.py`), code review of all 51 API routes, and automated exploit-vector tests (`backend/tests/test_audit_security_ai.py`, `backend/tests/test_opstwin.py`).

---

## 1. Security Controls Verified

| Domain | Control & Implementation | Audit Test Result |
| :--- | :--- | :--- |
| **Authentication & Passwords** | Argon2id hashing (`argon2-cffi`), HS256 JWT with `exp`/`iat`/`org_id`/`role` claims, WebSocket token check. | Passed (`401` on invalid creds/missing token, WS disconnect on missing token). |
| **RBAC & Tenant Isolation** | `require_roles("admin", "operator")` on mutating routes; `get_authorized_project` / `get_authorized_service` filter by `organization_id`. | Passed (`viewer` gets `403`, cross-tenant project access gets `404`). |
| **SQL Injection** | 100% SQLAlchemy 2.0 ORM parameterized `select()` statements + strict regex/EmailStr Pydantic schemas. | Passed (`' OR 1=1 --` and `; DROP TABLE` rejected `422`). |
| **XSS & CSV Formula Injection** | React JSX auto-escaping + CSP (`default-src 'self'; frame-ancestors 'none'`) + `_csv_safe()` neutralizing leading `=`, `+`, `-`, `@`, `\t`, `\r` (CWE-1236). | Passed (unit + Playwright verification). |
| **SSRF Protection** | `validate_service_url()` rejects non-HTTP(S) schemes, embedded `user:pass@`, cloud metadata IPs (`169.254.169.254`), and private/loopback/reserved IPs on non-lab services. | Passed (`400` on all SSRF vectors). |
| **Exposed Secrets & Log Redaction** | `redact_secrets()` masks Bearer tokens, `AIza...` keys, `sk-...` keys, `password=...`, and Postgres DSNs in logs; `safe_summary()` omits keys. | Passed (`scripts/security_check.py` scanned 69 files with 0 findings). |
| **CORS & HTTP Hardening** | Wildcard `*` stripped from `cors_origin_list`; `X-Content-Type-Options: nosniff`, `X-Frame-Options: DENY`, `Referrer-Policy`, `Permissions-Policy`, rate limiter (`429`). | Passed (`429` verified on rate limiter). |
| **Recovery & Simulation Boundaries** | Simulations restricted to `is_lab_service && simulation_allowed && LAB_ALLOWLIST_HOSTS`; recovery requires `approved` status, cooldown, and never runs AI shell commands. | Passed (`403` on non-lab sim and unapproved recovery). |
| **AI Prompt Injection** | `sanitize_untrusted_text()` strips control chars/directives and wraps telemetry in `<UNTRUSTED_TELEMETRY>`. | Passed (`[FILTERED_DIRECTIVE]` verified). |

---

## 2. Security Issues Discovered & Resolved During Audit
1. **Cross-Tenant `incident_id` IDOR in Recovery Proposals (`CWE-639`)**: `create_recovery_proposal` accepted an arbitrary `incident_id` without confirming it belonged to the target service's `project_id`. **Fix**: Added strict `inc.project_id != svc.project_id` check returning `404`.
2. **CSV Formula Injection (`CWE-1236`)**: Raw service error strings and recovery details in `/export/csv` were written verbatim. **Fix**: Added `_csv_safe()` prefixing dangerous formula characters with `'`.
3. **Production Default Secret & Wildcard CORS Guard**: Added `Settings.validate_production_security()` invoked on FastAPI lifespan startup to refuse booting in `environment="production"` with default `JWT_SECRET_KEY` or wildcard `*` CORS.
4. **Missing CSP / Permissions Headers**: Added `Content-Security-Policy` and `Permissions-Policy` in `main.py` middleware.
