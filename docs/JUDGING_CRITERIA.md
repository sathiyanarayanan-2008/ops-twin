# Official Judging Criteria Mapping (`docs/JUDGING_CRITERIA.md`)

**Project**: OpsTwin AI – Multi-Agent Infrastructure Reliability Engineer with Digital Twin  
**Team**: Team Hackers | **Challenge**: Infriqa Design. Build. Operate. Challenge 2026

---

## 1. Design – 25%
| Sub-Criterion | Implementation & Source Files | Verified Evidence |
| :--- | :--- | :--- |
| **Scalable Architecture** | Decoupled Next.js 14 UI, FastAPI control plane ([main.py](file:///c:/Users/Administrator/Desktop/ops-twin/backend/app/main.py)), dedicated async worker ([worker.py](file:///c:/Users/Administrator/Desktop/ops-twin/backend/app/worker.py)), pooled PostgreSQL 16 ([session.py](file:///c:/Users/Administrator/Desktop/ops-twin/backend/app/db/session.py)), and isolated lab containers. | [CLOUD_ARCHITECTURE.md](CLOUD_ARCHITECTURE.md), [system_architecture.svg](diagrams/system_architecture.svg) |
| **Agents, APIs & Data Pipelines** | 51 OpenAPI-documented routes, 16-table normalized Alembic schema ([models.py](file:///c:/Users/Administrator/Desktop/ops-twin/backend/app/db/models.py), [0001_initial_schema.py](file:///c:/Users/Administrator/Desktop/ops-twin/backend/alembic/versions/0001_initial_schema.py)), WebSocket live stream ([ws_manager.py](file:///c:/Users/Administrator/Desktop/ops-twin/backend/app/services/ws_manager.py)), and 6 specialized agents ([agents.py](file:///c:/Users/Administrator/Desktop/ops-twin/backend/app/services/agents.py)). | [API.md](API.md), [AI_AGENTS.md](AI_AGENTS.md) |
| **Cloud Infrastructure Dependencies** | Multi-container Dockerfiles, `docker-compose.yml` + `docker-compose.prod.yml`, health/readiness probes, Prometheus/OTel collectors ([infra/](file:///c:/Users/Administrator/Desktop/ops-twin/infra/prometheus.yml)), and explicit Infriqa Studio/Managed mapping. | [INFRIQA_DEPLOYMENT.md](INFRIQA_DEPLOYMENT.md) |

---

## 2. Build – 30%
| Sub-Criterion | Implementation & Source Files | Verified Evidence |
| :--- | :--- | :--- |
| **Functional Full-Stack Application** | All 12 Next.js App Router pages (`frontend/src/app/`) with React Flow 2D + Three.js 3D Digital Twin, Recharts analytics, dark/light theme, and notification center. | [03-dashboard.png](../evidence/screenshots/03-dashboard.png), [04-digital-twin.png](../evidence/screenshots/04-digital-twin.png), [04b-digital-twin-3d.png](../evidence/screenshots/04b-digital-twin-3d.png), [playwright_test_output.txt](../evidence/tests/playwright_test_output.txt) (`2/2` passed) |
| **Real AI Engineering** | Role-sliced context (`-57.13%` prompt tokens), duplicate-run cache, Pydantic `AgentStructuredOutput` validation, bounded retries/timeouts, prompt-injection sanitization, and honest `deterministic_rules` fallback. | [test_audit_security_ai.py](file:///c:/Users/Administrator/Desktop/ops-twin/backend/tests/test_audit_security_ai.py) (Gemini/OpenAI schema + timeout/429/503/JSON resilience tests passed) |
| **Backend Implementation** | Concurrent `httpx` telemetry poller ([monitor.py](file:///c:/Users/Administrator/Desktop/ops-twin/backend/app/services/monitor.py)), MAD robust z-score anomaly detector ([anomaly.py](file:///c:/Users/Administrator/Desktop/ops-twin/backend/app/services/anomaly.py)), Argon2+JWT RBAC, SSRF guard ([security.py](file:///c:/Users/Administrator/Desktop/ops-twin/backend/app/core/security.py)). | [pytest_output.txt](../evidence/tests/pytest_output.txt) (`15/15` passed), `mypy` (0 errors in 37 files), `ruff` (pass) |
| **Repeatable CI/CD** | [ci.yml](file:///c:/Users/Administrator/Desktop/ops-twin/.github/workflows/ci.yml) (lint, typecheck, Pytest, Vitest, `pip-audit`, `npm audit`, Docker validation) + approval-gated [deploy.yml](file:///c:/Users/Administrator/Desktop/ops-twin/.github/workflows/deploy.yml). | [CI_CD.md](CI_CD.md), [vitest_output.txt](../evidence/tests/vitest_output.txt) (`3/3` passed) |

---

## 3. Operate – 30%
| Sub-Criterion | Implementation & Source Files | Verified Evidence |
| :--- | :--- | :--- |
| **Production Monitoring** | `/health`, `/ready` (`SELECT 1`), Prometheus `/metrics` (16 metric families covering availability, latency, CPU/mem, DB, AI, agent duration, deployment health), OpenTelemetry spans. | [prometheus_metrics_sample.txt](../evidence/monitoring/prometheus_metrics_sample.txt), [deployment_smoke_results.json](../evidence/deployment/deployment_smoke_results.json) |
| **Operational Diagnostics** | Automatic incident creation on severe MAD anomalies (`+88.01σ` latency, `-6.0σ`/`+33.33σ` HTTP 503), 6-agent root-cause & blast-radius reports. | [experiment_latency_results.json](../evidence/incidents/experiment_latency_results.json), [experiment_http503_results.json](../evidence/incidents/experiment_http503_results.json) |
| **Resource Efficiency** | Measured `-52.63%` avg poll latency (`2367.47 ms -> 1121.51 ms`), `-57.13%` agent token payload, `10 -> 4` Digital Twin SQL queries, and background-tab polling pause. | [optimization_comparison.json](../evidence/benchmarks/optimization_comparison.json), [PERFORMANCE_BENCHMARKS.md](PERFORMANCE_BENCHMARKS.md) |
| **Security & Resilience** | SSRF protection, SQLi rejection, CWE-1236 CSV sanitization, cross-tenant IDOR fix, CORS wildcard guard, rate limiter, and allowlist-bounded fault lab. | [SECURITY_AUDIT.md](SECURITY_AUDIT.md), [security_scan_output.txt](../evidence/security/security_scan_output.txt) |
| **Verified Recovery** | Mandatory human approval (`403` blocked when unapproved), cooldowns, audit log, automatic fault cleanup, and post-check restoration (`100%` availability, `38.33 ms` P50). | [recovery_verification_records.json](../evidence/recovery/recovery_verification_records.json), [latency_experiment.svg](../evidence/benchmarks/latency_experiment.svg), [http503_experiment.svg](../evidence/benchmarks/http503_experiment.svg) |

---

## 4. Innovation, Value and Demo – 15%
| Sub-Criterion | Implementation & Source Files | Verified Evidence |
| :--- | :--- | :--- |
| **Real-World Usefulness** | Closes the full SRE loop (Design → Detect → Investigate → Approve → Recover → Export Evidence) without risking external production systems or fabricating metrics. | [PROBLEM_AND_SOLUTION.md](PROBLEM_AND_SOLUTION.md), [11-evidence.png](../evidence/screenshots/11-evidence.png) |
| **Originality** | Combines an interactive 2D React Flow + 3D Three.js Digital Twin with a 6-agent schema-validated investigation pipeline and repeatable chaos-to-evidence benchmarks. | [04-digital-twin.png](../evidence/screenshots/04-digital-twin.png), [04b-digital-twin-3d.png](../evidence/screenshots/04b-digital-twin-3d.png), [07-investigations.png](../evidence/screenshots/07-investigations.png) |
| **Presentation & Walkthrough** | Structured 4–5 minute Design → Build → Operate demo script backed by 13 real UI screenshots and verified operational artifacts. | [FINAL_DEMO_SCRIPT.md](FINAL_DEMO_SCRIPT.md), [evidence/README.md](../evidence/README.md) |
