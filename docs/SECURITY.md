# Security Architecture (`docs/SECURITY.md`)

OpsTwin AI implements defense-in-depth across authentication, network boundaries, AI orchestration, and auditability:

1. **Password Hashing**: Argon2id via `argon2-cffi` (`backend/app/core/security.py`).
2. **Session / Token Security**: Signed HS256 JWT tokens with expiration (`ACCESS_TOKEN_EXPIRE_MINUTES`) and tenant `org_id` + `role` claims. WebSocket connections verify JWT prior to accepting frames.
3. **RBAC & Tenant Isolation**: Every project/service/incident/recovery endpoint enforces `organization_id` scoping and role checks (`admin`, `operator`, `viewer`).
4. **SSRF Protection**: `validate_service_url()` rejects non-HTTP(S) schemes, embedded credentials, cloud metadata IPs (`169.254.169.254`, `metadata.google.internal`), and private/loopback/reserved IPs for newly registered non-lab services.
5. **Failure Injection Boundary**: Only services explicitly flagged `is_lab_service=True`, `simulation_allowed=True`, AND residing on `LAB_ALLOWLIST_HOSTS` may receive fault injection.
6. **Human-in-the-Loop Remediation**: State-changing recovery actions require an explicit `approved` `RecoveryApproval` record, enforce per-service cooldowns (`RECOVERY_COOLDOWN_SECONDS`), and never execute arbitrary AI-generated shell commands.
7. **Secret Redaction & Prompt-Injection Defense**: `redact_secrets()` masks Bearer tokens, Gemini keys (`AIza...`), OpenAI keys (`sk-...`), and database DSN passwords in structured JSON logs and sanitized telemetry. `sanitize_untrusted_text()` neutralizes injection directives and wraps telemetry in `<UNTRUSTED_TELEMETRY>`.
8. **HTTP Hardening**: Restricted `CORS_ORIGINS`, sliding-window per-IP rate limiter, `X-Content-Type-Options: nosniff`, `X-Frame-Options: DENY`, and `Referrer-Policy: strict-origin-when-cross-origin`.
9. **Static Verification**: Run `python scripts/security_check.py` to scan source files for hardcoded secrets or dangerous shell/eval calls.
