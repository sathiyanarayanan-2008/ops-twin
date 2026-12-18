"""Production-readiness audit tests for AI resilience, security hardening, and auto-incident flows."""

import json
from datetime import UTC, datetime, timedelta
from unittest.mock import patch

import httpx
import pytest
from fastapi.testclient import TestClient
from sqlalchemy import select

from app.core.config import Settings
from app.core.security import SlidingWindowRateLimiter
from app.db.models import Service, SimulationRun
from app.db.session import SessionLocal
from app.services.evidence import _csv_safe
from app.services.simulator import cleanup_expired_simulations
from tests.conftest import auth_headers


def _valid_agent_json(agent_name: str) -> str:
    return json.dumps(
        {
            "agent_name": agent_name,
            "incident_summary": f"Telemetry indicates latency spike analyzed by {agent_name}.",
            "supporting_evidence": ["Measured latency 520ms vs 25ms median baseline"],
            "probable_root_cause": "Bounded latency fault active on lab service",
            "alternative_explanations": ["Downstream lock contention"],
            "affected_services": ["lab-db-service", "lab-api-gateway"],
            "confidence": 0.92,
            "uncertainty_notes": "Verified against 12 historical samples.",
            "recommended_action": "disable_simulated_fault",
            "verification_criteria": ["Latency returns below 100ms for 3 consecutive polls"],
            "details": {"llm_verified": True},
        }
    )


def test_ai_provider_gemini_and_openai_structured_validation(client: TestClient):
    op_h = auth_headers(client, "operator@opstwin.dev", "OpsTwinOps!2026")
    services = client.get("/api/v1/projects/1/services", headers=op_h).json()
    svc_id = services[0]["id"]
    inc_id = client.post(
        "/api/v1/incidents/projects/1",
        headers=op_h,
        json={"service_id": svc_id, "title": "AI Schema Validation Test", "severity": "high"},
    ).json()["id"]

    # 1. Mock Gemini success
    gemini_settings = Settings(
        ai_provider="gemini",
        gemini_api_key="test-gemini-key-only",
        ai_max_retries=1,
        ai_request_timeout_seconds=5,
    )

    async def fake_gemini_post(self, url, **kwargs):
        agent_hint = "Observer Agent"
        sys_text = kwargs["json"]["systemInstruction"]["parts"][0]["text"]
        for name in ["Observer Agent", "Detective Agent", "Impact Agent", "Recovery Agent", "FinOps Agent", "Verification Agent"]:
            if name in sys_text:
                agent_hint = name
                break
        req = httpx.Request("POST", url)
        return httpx.Response(
            200,
            request=req,
            json={"candidates": [{"content": {"parts": [{"text": _valid_agent_json(agent_hint)}]}}]},
        )

    with (
        patch("app.services.agents.get_settings", return_value=gemini_settings),
        patch.object(httpx.AsyncClient, "post", new=fake_gemini_post),
    ):
        resp = client.post(f"/api/v1/incidents/{inc_id}/investigate", headers=op_h)
        assert resp.status_code == 200
        data = resp.json()
        assert data["ai_configured"] is True
        assert data["incident"]["investigation_mode"] == "llm_gemini"
        assert len(data["agent_runs"]) == 6
        assert all(r["execution_mode"] == "llm_gemini" for r in data["agent_runs"])

    # 2. Mock OpenAI-compatible success
    openai_settings = Settings(
        ai_provider="openai_compatible",
        openai_api_key="test-openai-key-only",
        ai_max_retries=0,
    )

    async def fake_openai_post(self, url, **kwargs):
        req = httpx.Request("POST", url)
        return httpx.Response(
            200,
            request=req,
            json={"choices": [{"message": {"content": _valid_agent_json("Agent")}}]},
        )

    with (
        patch("app.services.agents.get_settings", return_value=openai_settings),
        patch.object(httpx.AsyncClient, "post", new=fake_openai_post),
    ):
        resp = client.post(f"/api/v1/incidents/{inc_id}/investigate?force=true", headers=op_h)
        assert resp.status_code == 200
        assert resp.json()["incident"]["investigation_mode"] == "llm_openai_compatible"


@pytest.mark.parametrize(
    "failure_mode,expected_fragment",
    [
        ("timeout", "timed out"),
        ("rate_limit", "HTTP 429"),
        ("server_error", "HTTP 503"),
        ("invalid_json", "JSONDecodeError"),
        ("invalid_schema", "ValidationError"),
    ],
)
def test_ai_resilience_timeout_ratelimit_and_invalid_responses(
    client: TestClient, failure_mode: str, expected_fragment: str
):
    op_h = auth_headers(client, "operator@opstwin.dev", "OpsTwinOps!2026")
    services = client.get("/api/v1/projects/1/services", headers=op_h).json()
    inc_id = client.post(
        "/api/v1/incidents/projects/1",
        headers=op_h,
        json={"service_id": services[0]["id"], "title": f"AI Failure {failure_mode}", "severity": "medium"},
    ).json()["id"]

    cfg = Settings(
        ai_provider="gemini",
        gemini_api_key="test-gemini-key-only",
        ai_max_retries=1,
        ai_request_timeout_seconds=2,
    )

    async def failing_post(self, url, **kwargs):
        req = httpx.Request("POST", url)
        if failure_mode == "timeout":
            raise httpx.ReadTimeout("Simulated read timeout", request=req)
        if failure_mode == "rate_limit":
            return httpx.Response(429, request=req, text="Too Many Requests")
        if failure_mode == "server_error":
            return httpx.Response(503, request=req, text="Upstream Unavailable")
        if failure_mode == "invalid_json":
            return httpx.Response(
                200,
                request=req,
                json={"candidates": [{"content": {"parts": [{"text": "{not-valid-json"}]}}]},
            )
        # invalid_schema: missing required fields
        return httpx.Response(
            200,
            request=req,
            json={"candidates": [{"content": {"parts": [{"text": json.dumps({"bad": 123})}]}}]},
        )

    with (
        patch("app.services.agents.get_settings", return_value=cfg),
        patch.object(httpx.AsyncClient, "post", new=failing_post),
    ):
        resp = client.post(f"/api/v1/incidents/{inc_id}/investigate", headers=op_h)
        assert resp.status_code == 200
        body = resp.json()
        assert body["incident"]["investigation_mode"] == "deterministic_rules"
        assert len(body["agent_runs"]) == 6
        for run in body["agent_runs"]:
            assert run["execution_mode"] == "deterministic_rules"
            assert run["error_message"] is not None
            assert expected_fragment in run["error_message"]


def test_security_sqli_csv_injection_cors_idor_and_ratelimit(client: TestClient):
    op_h = auth_headers(client, "operator@opstwin.dev", "OpsTwinOps!2026")

    # 1. SQLi payloads rejected cleanly by validation / parameterized queries
    sqli_login = client.post(
        "/api/v1/auth/login",
        json={"email": "admin@opstwin.dev' OR 1=1 --", "password": "x"},
    )
    assert sqli_login.status_code == 422

    sqli_slug = client.post(
        "/api/v1/projects/1/services",
        headers=op_h,
        json={
            "name": "SQLi Test",
            "slug": "bad; DROP TABLE services;--",
            "service_type": "api",
            "base_url": "https://example.com",
        },
    )
    assert sqli_slug.status_code == 422

    # 2. CSV Formula Injection sanitization (CWE-1236)
    assert _csv_safe("=cmd|' /C calc'!A0") == "'=cmd|' /C calc'!A0"
    assert _csv_safe("+SUM(1,2)") == "'+SUM(1,2)"
    assert _csv_safe("-1+1") == "'-1+1"
    assert _csv_safe("@SUM(A1)") == "'@SUM(A1)"
    assert _csv_safe("normal error") == "normal error"

    # 3. CORS wildcard stripping & Production JWT Secret guard
    prod_bad_jwt = Settings(
        environment="production",
        jwt_secret_key="dev-only-insecure-secret-change-me-before-production-32bytes",
        cors_origins="*,https://app.example.com",
    )
    assert "*" not in prod_bad_jwt.cors_origin_list
    with pytest.raises(RuntimeError, match="JWT_SECRET_KEY"):
        prod_bad_jwt.validate_production_security()

    prod_bad_cors = Settings(
        environment="production",
        jwt_secret_key="x" * 64,
        cors_origins="*",
    )
    with pytest.raises(RuntimeError, match="CORS_ORIGINS"):
        prod_bad_cors.validate_production_security()

    # 4. Cross-tenant incident_id IDOR on recovery proposal blocked
    reg = client.post(
        "/api/v1/auth/register",
        json={
            "email": "idor_tenant@example.com",
            "full_name": "IDOR Tester",
            "password": "StrongPassword!123",
            "organization_name": "Isolated Org",
        },
    )
    t_headers = {"Authorization": f"Bearer {reg.json()['access_token']}"}
    t_projects = client.get("/api/v1/projects", headers=t_headers).json()
    t_proj_id = t_projects[0]["id"]
    # Create an incident in Tenant 1
    svcs_p1 = client.get("/api/v1/projects/1/services", headers=op_h).json()
    p1_inc_id = client.post(
        "/api/v1/incidents/projects/1",
        headers=op_h,
        json={"service_id": svcs_p1[0]["id"], "title": "Tenant 1 Private Incident", "severity": "low"},
    ).json()["id"]

    # Register public service in Tenant 2 (literal public IP avoids offline DNS lookup) and try linking Tenant 1 incident_id -> must 404
    t_svc = client.post(
        f"/api/v1/projects/{t_proj_id}/services",
        headers=t_headers,
        json={
            "name": "Public API",
            "slug": "public-api",
            "service_type": "api",
            "base_url": "https://93.184.216.34",
        },
    ).json()
    idor_resp = client.post(
        f"/api/v1/recovery/projects/{t_proj_id}/propose",
        headers=t_headers,
        json={
            "service_id": t_svc["id"],
            "incident_id": p1_inc_id,
            "action_type": "rerun_health_check",
            "reason": "Cross-tenant link test",
            "rollback_plan": "None needed",
        },
    )
    assert idor_resp.status_code == 404

    # 5. Rate limiter enforcement
    limiter = SlidingWindowRateLimiter(max_requests_per_minute=2)
    limiter.check("10.1.1.1")
    limiter.check("10.1.1.1")
    with pytest.raises(Exception) as exc_info:
        limiter.check("10.1.1.1")
    assert "429" in str(exc_info.value)


@pytest.mark.asyncio
async def test_expired_simulation_auto_cleanup_and_http_503_benchmark(client: TestClient):
    op_h = auth_headers(client, "operator@opstwin.dev", "OpsTwinOps!2026")

    # Verify auto-cleanup clears expired simulation
    with SessionLocal() as db:
        db_svc = db.scalar(select(Service).where(Service.slug == "lab-db-service"))
        assert db_svc is not None
        expired_sim = SimulationRun(
            project_id=db_svc.project_id,
            service_id=db_svc.id,
            triggered_by=1,
            fault_type="http_503",
            intensity=1.0,
            duration_seconds=5,
            status="active",
            started_at=datetime.now(UTC) - timedelta(seconds=30),
            expires_at=datetime.now(UTC) - timedelta(seconds=5),
        )
        db.add(expired_sim)
        db.commit()
        cleaned = await cleanup_expired_simulations(db)
        assert cleaned >= 1
        db.refresh(expired_sim)
        assert expired_sim.status == "expired"

    # Execute live HTTP 503 controlled 7-step benchmark via API targeting live lab-db-service
    bench = client.post(
        "/api/v1/evidence/projects/1/benchmark?fault_type=http_503&service_slug=lab-db-service",
        headers=op_h,
    )
    assert bench.status_code == 200, bench.text
    b_data = bench.json()
    assert b_data["fault_type"] == "http_503"
    assert b_data["degraded_metrics"]["availability_pct"] == 0.0
    assert b_data["recovered_metrics"]["availability_pct"] == 100.0
    assert b_data["verification_passed"] is True
    assert "stage_timings_ms" in b_data
