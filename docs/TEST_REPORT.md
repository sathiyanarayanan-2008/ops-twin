# Automated Test Report (`docs/TEST_REPORT.md`)

**Audit Date (UTC)**: `2026-12-18`  
**Environment**: Windows 11, Python 3.12.10, Node.js v26.14.0, Google Chrome (Playwright headless)

---

## 1. Execution Summary

| Suite | Tool | Executed | Passed | Failed | Skipped | Notes |
| :--- | :--- | :---: | :---: | :---: | :---: | :--- |
| Backend Unit, API, DB, AI & Security | `pytest` | 15 | 15 | 0 | 0 | Includes live `lab_services.db_service` HTTP process |
| Frontend Component Tests | `vitest` | 3 | 3 | 0 | 0 | Tests `formatMetric` (`N/A` vs `0`), badges, landing page |
| End-to-End Browser & UI Audit | `playwright` | 2 | 2 | 0 | 0 | Real Chromium across all 12 pages + mobile nav + zero console errors |
| Backend Lint & Typecheck | `ruff` + `mypy` | 37 files | Pass | 0 | 0 | Zero lint or strict typing issues |
| Frontend Lint, Typecheck & Build | `next lint` + `tsc` + `next build` | 16 routes | Pass | 0 | 0 | Clean production bundle |
| Static Secret & Shell Scan | `scripts/security_check.py` | 69 files | Pass | 0 | 0 | Zero hardcoded keys or dangerous `eval`/`shell=True` calls |

---

## 2. Backend Pytest Case Breakdown (`15/15 Passed`)

### Core & Integration (`backend/tests/test_opstwin.py`)
1. `test_health_and_readiness` — Verifies `/health`, `/ready`, and Prometheus `/metrics` (`opstwin_http_requests_total`).
2. `test_authentication_and_tenant_isolation` — Verifies unauthenticated `401`, invalid password `401`, tenant registration `201`, and cross-tenant isolation `404`.
3. `test_rbac_and_ssrf_protection` — Verifies `viewer` role blocked with `403` and SSRF payloads (`169.254.169.254`, `127.0.0.1`, `10.0.0.5`, `file://`, embedded credentials) rejected with `400`.
4. `test_secret_redaction_and_prompt_injection_sanitization` — Verifies Bearer tokens, Gemini keys, and passwords masked; prompt injection directives neutralized.
5. `test_anomaly_detection_requires_minimum_history_and_detects_spike` — Verifies `< 12` samples returns `insufficient_history`, and `>= 12` samples detects `650 ms` spike.
6. `test_end_to_end_monitoring_simulation_investigation_recovery_evidence` — Full workflow against live HTTP lab service: blocked non-lab simulation (`403`), live poll, fault injection, 6-agent schema validation, unapproved recovery block (`403`), approval + verified execution, twin, analytics, JSON & CSV exports.
7. `test_websocket_auth_and_connection` — Verifies unauthenticated WS rejected (`WebSocketDisconnect`) and JWT-authenticated WS succeeds.

### AI Resilience, Security & Auto-Cleanup (`backend/tests/test_audit_security_ai.py`)
8. `test_ai_provider_gemini_and_openai_structured_validation` — Mocked HTTP transport verifying valid Gemini & OpenAI-compatible 6-agent structured JSON outputs.
9–13. `test_ai_resilience_timeout_ratelimit_and_invalid_responses` (5 parametrized cases: `timeout`, `HTTP 429`, `HTTP 503`, `JSONDecodeError`, `ValidationError`) — Verifies bounded retries, clean fallback to `deterministic_rules`, and recorded `error_message` diagnostics.
14. `test_security_sqli_csv_injection_cors_idor_and_ratelimit` — Verifies SQLi input rejection (`422`), CSV formula neutralization (`_csv_safe`), CORS wildcard stripping, production default `JWT_SECRET_KEY` rejection, cross-tenant `incident_id` IDOR rejection (`404`), and sliding-window rate limiter (`429`).
15. `test_expired_simulation_auto_cleanup_and_http_503_benchmark` — Verifies `cleanup_expired_simulations` expires stale active simulations and executes a live 7-step `http_503` benchmark with `verification_passed=True`.

---

## 3. Real AI Credential Status (Blocker Notice)
- `GEMINI_API_KEY` and `OPENAI_API_KEY` were **not provisioned** in the audit environment (`AI_PROVIDER=none`).
- **Live external LLM API calls** were therefore **not executed**; instead, provider serialization, timeout handling, HTTP 429 rate-limit handling, HTTP 503 provider failures, malformed JSON, and Pydantic schema validation were verified via HTTP transport mocks, while live runtime experiments ran in explicitly labeled `deterministic_rules` mode.
