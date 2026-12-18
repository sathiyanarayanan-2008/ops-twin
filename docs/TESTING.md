# Testing Guide (`docs/TESTING.md`)

## Test Suites

### 1. Backend Integration & Security Suite (Pytest)
Location: `backend/tests/test_opstwin.py`
Covers:
- `/health`, `/ready`, and `/metrics` Prometheus exposition
- User registration, login, invalid credentials (`401`), and multi-tenant isolation (`404`)
- Role-based access control (`viewer` blocked with `403`)
- SSRF prevention (`169.254.169.254`, `127.0.0.1`, `10.0.0.5`, `file://`, embedded credentials rejected with `400`)
- Secret redaction (`Bearer`, `AIza...`, `password=...`) and AI prompt-injection neutralization
- Minimum baseline sample requirement (`< 12` samples returns `insufficient_history`) and robust z-score spike detection
- Live HTTP monitoring against an isolated `lab_services.db_service` process
- Bounded failure injection safety (non-lab service rejected with `403`)
- 6-agent investigation with Pydantic `AgentStructuredOutput` validation and explicit `deterministic_rules` labeling
- Human-approval enforcement (unapproved recovery execution rejected with `403`) and post-recovery verification
- Digital twin graph, analytics cost disclaimer, JSON/CSV evidence exports, and WebSocket auth (`4401` on missing token)

Run:
```bash
cd backend
.\.venv\Scripts\pytest.exe -v
```

### 2. Frontend Unit & Component Suite (Vitest)
Location: `frontend/tests/ui.test.tsx`
Covers `formatMetric` (`N/A` vs `0`), `StatusBadge`, `EmptyState`, and Landing Page lifecycle sections.

Run:
```bash
cd frontend
npm.cmd test
```

### 3. Frontend End-to-End Navigation Suite (Playwright)
Location: `frontend/e2e/opstwin.spec.ts`
Covers landing -> login -> dashboard -> all 10 command center pages when backend + frontend are running.

Run (with backend on `:8000` and frontend on `:3000`):
```bash
cd frontend
npx playwright test
```

### 4. Static Security, Lint, Typecheck & Build Verification
```bash
backend\.venv\Scripts\python.exe scripts\security_check.py
cd backend && .\.venv\Scripts\ruff.exe check app tests && .\.venv\Scripts\mypy.exe app
cd frontend && npm.cmd run lint && npm.cmd run typecheck && npm.cmd run build
```
