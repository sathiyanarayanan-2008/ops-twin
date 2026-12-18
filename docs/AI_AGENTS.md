# Multi-Agent AI Architecture (`docs/AI_AGENTS.md`)

OpsTwin AI implements six specialized reliability engineering agents in `backend/app/services/agents.py`:

| Order | Agent | Responsibility |
| :--- | :--- | :--- |
| 1 | **Observer Agent** | Summarizes latest availability, HTTP status, latency, error rate, CPU, memory, and sample count. |
| 2 | **Detective Agent** | Correlates open threshold/anomaly alerts, raw error payloads, and active simulations to hypothesize root cause. |
| 3 | **Impact Agent** | Traverses reverse service dependencies in the Digital Twin to quantify upstream blast radius. |
| 4 | **Recovery Agent** | Recommends an allowlisted recovery strategy (`disable_simulated_fault`, `reset_lab_service`, `rerun_health_check`, or `recommend_rollback`). |
| 5 | **FinOps Agent** | Evaluates CPU/memory efficiency and computes estimated hourly run-rates from user-supplied unit rates (explicitly marked non-billing). |
| 6 | **Verification Agent** | Defines objective post-recovery verification criteria relative to baseline median latency and SLO thresholds. |

## Output Schema Contract (`AgentStructuredOutput`)
Every agent must return JSON validated by Pydantic:
- `agent_name`, `incident_summary`, `supporting_evidence[]`, `probable_root_cause`, `alternative_explanations[]`, `affected_services[]`, `confidence` (`0.0..1.0`), `uncertainty_notes`, `recommended_action`, `verification_criteria[]`, `details`.

## Safety & Honesty Guarantees
1. **Prompt-Injection Defense**: Untrusted error strings and titles are sanitized via `sanitize_untrusted_text()` and wrapped in `<UNTRUSTED_TELEMETRY>...</UNTRUSTED_TELEMETRY>` delimiters with system instructions to treat telemetry strictly as data.
2. **Bounded Retries & Timeouts**: Configurable `AI_REQUEST_TIMEOUT_SECONDS` (default 20s) and `AI_MAX_RETRIES` (default 2).
3. **No Fake LLM Claims**: When `AI_PROVIDER=none` or API keys are unset, the pipeline runs `_deterministic_agent_output()`, persists `execution_mode="deterministic_rules"` and `model_used="deterministic-rules-v1"`, and surfaces an explicit notice banner in the UI.
4. **No Shell Execution**: Agents cannot execute shell commands; recovery actions are strictly mapped to allowlisted API handlers requiring human approval.
