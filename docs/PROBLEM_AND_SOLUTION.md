# Problem and Solution Overview

## The Problem
Modern distributed applications combine API gateways, asynchronous workers, databases, and external AI services. When latency spikes or downstream dependencies degrade:
1. **Fragmented visibility**: Metrics, dependency topology, alerts, and incident timelines live in separate tools.
2. **Alert fatigue vs blind spots**: Static thresholds miss statistical distribution shifts, while uncalibrated ML alerts fire noisily before sufficient baseline history exists.
3. **Unsafe AI automation**: Granting an LLM direct shell or production remediation execution risks catastrophic misconfigurations and prompt-injection exploits.
4. **Unverified fixes**: Teams mark incidents resolved without structured before/after verification evidence.

## The OpsTwin AI Solution
OpsTwin AI unifies the **Design → Build → Operate** lifecycle in a single verifiable platform:
- **Design (Digital Twin)**: Models service dependencies explicitly in 2D (React Flow) and 3D (Three.js) with blast-radius traversal before failures happen.
- **Build (Safe Telemetry & Multi-Agent Diagnostics)**: Polls real HTTP endpoints (strictly distinguishing unavailable `N/A` metrics from `0`), applies MAD robust z-score detection gated by a minimum sample window, and orchestrates 6 specialized agents (`Observer`, `Detective`, `Impact`, `Recovery`, `FinOps`, `Verification`) with strict JSON schema validation and honest deterministic rule-based fallback when no LLM key is configured.
- **Operate (Controlled Chaos & Human-Gated Recovery)**: Lets SREs inject bounded, auto-expiring faults exclusively into isolated allowlisted lab microservices, requires explicit human approval and cooldown checks before remediation, verifies recovery against real post-action telemetry, and exports JSON/CSV/printable operational evidence.
