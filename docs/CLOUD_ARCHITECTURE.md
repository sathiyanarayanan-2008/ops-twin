# Cloud & System Architecture (`docs/CLOUD_ARCHITECTURE.md`)

> **Scope Transparency**: All application, data, monitoring, CI/CD, and security components below are implemented and verified locally (`127.0.0.1` + Chromium Playwright + Pytest). The **Infriqa Managed** hosting topology is the configured deployment target pending GitHub push and Infriqa workspace credentials (see [INFRIQA_DEPLOYMENT.md](INFRIQA_DEPLOYMENT.md)). Visual SVG diagram exports are located in [diagrams/system_architecture.svg](diagrams/system_architecture.svg) and [../evidence/benchmarks/](../evidence/benchmarks/).

---

## 1. Overall System & Application Architecture
```mermaid
flowchart LR
    UI["Next.js 14 Command Center (12 Pages, React Flow, Three.js, Recharts)"]
    API["FastAPI Control Plane (51 Routes, JWT RBAC, WS)"]
    WRK["Async Worker Process (Poll + Anomaly + Auto-Cleanup)"]
    DB[("PostgreSQL 16 / SQLAlchemy + Alembic (16 Tables)")]
    LAB["Isolated Lab Services (Gateway :9101 -> Worker :9102 -> DB :9103)"]

    UI <-->|"REST + WebSockets"| API
    API <-->|"Pooled SQL"| DB
    WRK <-->|"Pooled SQL"| DB
    API -->|"Concurrent httpx Probes"| LAB
    WRK -->|"Continuous Telemetry"| LAB
```

## 2. Cloud Infrastructure Architecture (Target Infriqa Managed)
```mermaid
flowchart TB
    User((Operator Browser)) -->|"HTTPS / WSS"| Edge["Infriqa Managed TLS Ingress"]
    subgraph InfriqaManaged["Infriqa Managed Runtime (Target Cloud — Pending Credentials)"]
        Edge --> FE["Frontend Container (frontend/Dockerfile :3000)"]
        Edge --> BE["Backend API Container (backend/Dockerfile :8000)"]
        WRK["Worker Container (python -m app.worker)"]
        PG[("Managed PostgreSQL 16 :5432")]
        subgraph LabNet["Isolated Demo Lab Namespace"]
            GW["lab-gateway :9101"]
            BW["lab-worker :9102"]
            DBS["lab-db-service :9103"]
        end
    end
    BE <-->|"TLS Pooled"| PG
    WRK <-->|"TLS Pooled"| PG
    BE -->|"Allowlist Only"| LabNet
    WRK -->|"Allowlist Only"| LabNet
```

## 3. Multi-Agent Orchestration
```mermaid
sequenceDiagram
    participant API as FastAPI Control Plane
    participant Slice as Role Context Slicer
    participant LLM as Gemini / OpenAI API (Optional)
    participant Rules as Deterministic Rule Engine
    participant Schema as Pydantic Validator

    API->>Slice: Gather incident telemetry + alerts + twin propagation
    loop 6 Agents (Observer -> Detective -> Impact -> Recovery -> FinOps -> Verification)
        Slice->>LLM: Send role-sliced <UNTRUSTED_TELEMETRY> JSON
        alt LLM Configured & Healthy
            LLM-->>Schema: Structured JSON
        else Missing Key / Timeout / 429 / 503 / Invalid
            Slice->>Rules: Generate deterministic diagnostics + record error_message
            Rules-->>Schema: Explicit deterministic_rules JSON
        end
        Schema-->>API: Persist AgentRun + InvestigationEvidence
    end
```

## 4. Database Entity Relationship Diagram (16 Tables)
```mermaid
erDiagram
    organizations ||--o{ users : contains
    organizations ||--o{ projects : owns
    organizations ||--o{ audit_logs : records
    projects ||--o{ services : registers
    projects ||--o{ service_dependencies : maps
    projects ||--o{ benchmark_runs : tracks
    projects ||--o{ deployment_records : logs
    services ||--o{ metric_samples : emits
    services ||--o{ alerts : triggers
    services ||--o{ incidents : experiences
    services ||--o{ simulation_runs : tests
    services ||--o{ recovery_approvals : targets
    incidents ||--o{ agent_runs : executes
    incidents ||--o{ investigation_evidence : stores
    incidents ||--o{ recovery_approvals : informs
    recovery_approvals ||--o{ recovery_actions : authorizes
```

## 5. Monitoring & Telemetry Pipeline
```mermaid
flowchart LR
    Lab["Lab Services / Registered Endpoints"] -->|"Concurrent httpx Probe"| Poller["monitor.py"]
    Poller -->|"Batch Insert MetricSample + Alerts"| DB[("PostgreSQL / SQLite")]
    Poller -->|"Live Push"| WS["WebSocket /ws/{project_id}"]
    BE["FastAPI /metrics & OTel"] -->|"10s Scrape"| Prom["Prometheus (infra/prometheus.yml)"]
    BE -->|"OTLP Spans"| OTel["OTel Collector (infra/otel-collector-config.yaml)"]
```

## 6. Incident Detection & Recovery Workflow
```mermaid
flowchart TD
    Base["1. Healthy Baseline (n>=12)"] --> Fault["2. Bounded Lab Fault Injected"]
    Fault --> Detect["3. MAD Z-Score Detects Anomaly"]
    Detect --> AutoInc["4. Auto-Open Incident + Twin Blast Radius"]
    AutoInc --> Agents["5. 6-Agent Root Cause & Recovery Proposal"]
    Agents --> Gate{"6. Human Operator Approval Gate"}
    Gate -->|"Unapproved"| Block["HTTP 403 Blocked"]
    Gate -->|"Approved"| Exec["7. Execute Allowlisted Clear + Post-Check Verify"]
    Exec --> Export["8. Persist & Export Operational Evidence"]
```

## 7. CI/CD Deployment Pipeline
```mermaid
flowchart LR
    Commit["Git Push / PR"] --> CI["ci.yml: Ruff, Mypy, Pytest, ESLint, TSC, Vitest, Next Build"]
    CI --> Scan["Security Check + pip-audit + npm audit + Docker Compose Validate"]
    Scan --> Stage["deploy.yml: Staging Rollout + Smoke Tests"]
    Stage --> Gate{"GitHub Environment Manual Approval"}
    Gate -->|"Approved"| Prod["Production Infriqa Rollout + Smoke Verification"]
```
