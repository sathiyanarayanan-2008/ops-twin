# System Architecture — OpsTwin AI

## 1. End-to-End Application & Telemetry Pipeline

```mermaid
flowchart TB
    subgraph ClientBoundary["Browser / Operator Boundary"]
        NextUI["Next.js 14 App Router UI\n(12 Pages, Dark/Light, Liquid Glass)"]
        Twin2D["React Flow 2D Topology"]
        Twin3D["Three.js 3D Twin Scene"]
        NextUI --- Twin2D
        NextUI --- Twin3D
    end

    subgraph ControlPlane["OpsTwin Control Plane (FastAPI)"]
        Auth["JWT + Argon2 + RBAC Middleware"]
        RateLimit["Sliding-Window Rate Limiter + Security Headers"]
        MonitorSvc["Live Monitor Poller (httpx)"]
        AnomalySvc["Statistical Anomaly Engine (MAD Z-Score)"]
        TwinSvc["Digital Twin & Blast-Radius Engine"]
        AgentOrch["6-Agent Investigation Orchestrator"]
        SimCtrl["Failure Simulation Controller (Lab Allowlist)"]
        RecOrch["Human-Approved Recovery Orchestrator"]
        EvidenceSvc["Analytics & Evidence Exporter (JSON/CSV)"]
        WS["WebSocket Broadcaster (/ws/{project_id})"]
    end

    subgraph AsyncWorker["Dedicated Worker Process"]
        WorkerLoop["app.worker (Continuous Poll, Anomaly Sweep, Expired Sim Cleanup)"]
    end

    subgraph DataTier["Persistence Layer (SQLAlchemy + Alembic)"]
        PG[("PostgreSQL 16 (Prod) / SQLite (Local Dev)\n16 Normalized Tables")]
    end

    subgraph AIProviders["External AI (Optional)"]
        Gemini["Gemini API / OpenAI-Compatible Endpoint"]
        Rules["Deterministic Rule Engine Fallback\n(Explicitly Labeled)"]
    end

    subgraph LabSandbox["Isolated Lab Microservices (Allowlisted)"]
        GW["lab-api-gateway (:9101)"]
        WRK["lab-backend-worker (:9102)"]
        DBS["lab-db-service (:9103)"]
        GW --> WRK
        GW --> DBS
        WRK --> DBS
    end

    NextUI <-->|"HTTPS/REST + WS"| Auth
    Auth --> RateLimit --> ControlPlane
    ControlPlane <--> PG
    WorkerLoop <--> PG
    WorkerLoop -->|"Poll /health & /metrics"| LabSandbox
    MonitorSvc -->|"Poll /health & /metrics"| LabSandbox
    SimCtrl -->|"Bounded /_fault/inject & /clear"| LabSandbox
    RecOrch -->|"Approved /_fault/clear & /reset"| LabSandbox
    AgentOrch -->|"Sanitized Telemetry JSON"| Gemini
    AgentOrch -->|"Fallback if No Key"| Rules
```

## 2. Multi-Agent Investigation Sequence

```mermaid
sequenceDiagram
    participant Op as SRE Operator
    participant API as FastAPI Control Plane
    participant DB as PostgreSQL / SQLite
    participant Agents as 6-Agent Pipeline
    participant LLM as Gemini / OpenAI or Rules
    participant Lab as Allowlisted Lab Service

    Op->>API: POST /api/v1/incidents/{id}/investigate
    API->>DB: Load service telemetry, open alerts, dependencies, active sims
    API->>Agents: Execute Observer -> Detective -> Impact -> Recovery -> FinOps -> Verification
    loop For each of 6 agents
        Agents->>LLM: Send <UNTRUSTED_TELEMETRY> + strict JSON schema
        LLM-->>Agents: Structured JSON (or deterministic_rules fallback)
        Agents->>Agents: Validate AgentStructuredOutput via Pydantic
    end
    Agents->>DB: Persist AgentRun (x6) & InvestigationEvidence bundle
    API-->>Op: Return validated 6-agent investigation + mode_notice
    Op->>API: Propose -> Approve -> Execute Recovery
    API->>Lab: POST /_fault/clear (after human approval + cooldown check)
    API->>Lab: Poll post-recovery /health & /metrics
    API->>DB: Persist RecoveryAction with verification_passed=true
```

## 3. Cloud & Security Boundaries (Infriqa Target)

```mermaid
flowchart LR
    Internet((Public Internet)) -->|"HTTPS TLS 1.3"| Ingress["Ingress / Reverse Proxy"]
    subgraph PrivateAppNet["Application Subnet"]
        Ingress --> FE["Frontend Container (:3000)"]
        Ingress --> BE["Backend API Container (:8000)"]
        WRK["Background Worker"]
    end
    subgraph PrivateDataNet["Restricted Data & Lab Subnet"]
        PG[("Managed PostgreSQL :5432")]
        LAB["Isolated Lab Containers (:9101-9103)"]
    end
    BE -->|"TLS / Private Pool"| PG
    WRK -->|"TLS / Private Pool"| PG
    BE -->|"Allowlisted Hosts Only"| LAB
    BE -.->|"Egress HTTPS (API Key in Secret Store)"| LLMAPI["Gemini / OpenAI API"]
```
