"""Statistical anomaly detection using rolling baselines and robust z-scores (Module 3)."""

import math
from datetime import UTC, datetime
from statistics import median
from typing import Any

from sqlalchemy import desc, select
from sqlalchemy.orm import Session

from app.core.config import get_settings
from app.core.telemetry import ANOMALIES_DETECTED_TOTAL
from app.db.models import Alert, Incident, MetricSample, Service, SimulationRun
from app.services.ws_manager import ws_manager


def _robust_z_score(values: list[float], latest: float) -> tuple[float, float, float]:
    """
    Compute robust z-score using Median and Median Absolute Deviation (MAD).
    Uses trimmed inliers when MAD is near zero so ongoing outage spikes in the tail
    do not inflate sigma and mask an active incident.
    Returns (baseline_median, scale_sigma, robust_z).
    """
    base_med = median(values)
    abs_devs = [abs(v - base_med) for v in values]
    mad = median(abs_devs)
    # 1.4826 scales MAD to match normal distribution std dev
    sigma = 1.4826 * mad
    if sigma < 1e-6:
        # Use trimmed inliers around the median so tail outliers cannot poison sigma
        sorted_devs = sorted(abs_devs)
        cutoff_idx = max(2, int(len(sorted_devs) * 0.8))
        inlier_devs = sorted_devs[:cutoff_idx]
        var = sum(d * d for d in inlier_devs) / max(1, len(inlier_devs) - 1)
        sigma = math.sqrt(var)
    if sigma < 1e-6:
        # Completely constant baseline: compute relative deviation scale
        sigma = max(abs(base_med) * 0.15, 1.0)
    z = (latest - base_med) / sigma
    return round(base_med, 3), round(sigma, 3), round(z, 2)


def detect_anomalies_for_service(
    db: Session,
    svc: Service,
    min_samples: int | None = None,
    window_size: int = 40,
) -> dict[str, Any]:
    """
    Evaluate latest telemetry against a rolling historical baseline.
    Strictly requires `min_samples` historical observations before issuing learned-baseline alerts.
    """
    settings = get_settings()
    required = min_samples if min_samples is not None else settings.anomaly_min_samples

    samples = list(
        db.scalars(
            select(MetricSample)
            .where(MetricSample.service_id == svc.id)
            .order_by(desc(MetricSample.recorded_at), desc(MetricSample.id))
            .limit(window_size + 1)
        )
    )
    samples.reverse()  # oldest -> newest

    if len(samples) < required:
        return {
            "service_id": svc.id,
            "service_slug": svc.slug,
            "status": "insufficient_history",
            "samples_available": len(samples),
            "samples_required": required,
            "anomalies": [],
        }

    history = samples[:-1]
    latest = samples[-1]
    detected: list[dict[str, Any]] = []

    # Use clean non-fault-window samples for the learned baseline when sufficient clean history exists
    clean_history = [s for s in history if s.source not in {"simulation_during", "benchmark_degraded"}]
    baseline_history = clean_history if len(clean_history) >= max(6, required - 2) else history

    # 1. Availability drop check against historical uptime
    hist_up_rate = sum(1 for s in baseline_history if s.is_up) / len(baseline_history)
    if not latest.is_up and hist_up_rate >= 0.7:
        anomaly = {
            "metric_name": "availability",
            "severity": "critical",
            "observed_value": 0.0,
            "baseline_value": round(hist_up_rate * 100.0, 2),
            "z_score": -6.0,
            "confidence": round(min(0.99, 0.75 + 0.24 * hist_up_rate), 2),
            "reason": f"Service became unavailable while historical availability was {hist_up_rate * 100:.1f}%.",
            "evidence": {
                "sample_count": len(baseline_history),
                "http_status": latest.http_status,
                "raw_error": latest.raw_error,
            },
        }
        detected.append(anomaly)

    # 2. Continuous metric anomaly checks (latency spike, error spike, CPU spike, throughput shift)
    metric_specs = [
        ("latency_ms", "high", 3.2, True, "Latency spike"),
        ("error_rate_pct", "high", 3.0, True, "Error rate surge"),
        ("cpu_pct", "warning", 3.2, True, "Abnormal CPU usage"),
        ("throughput_rps", "medium", 3.5, False, "Abnormal request throughput shift"),
    ]

    for field_name, default_sev, z_thresh, upper_only, label in metric_specs:
        latest_val = getattr(latest, field_name)
        if latest_val is None:
            continue
        hist_vals = [float(getattr(s, field_name)) for s in baseline_history if getattr(s, field_name) is not None]
        if len(hist_vals) < max(6, required - 2):
            continue

        base_med, sigma, z = _robust_z_score(hist_vals, float(latest_val))
        triggered = (z >= z_thresh) if upper_only else (abs(z) >= z_thresh)
        # Guard against tiny clinically insignificant fluctuations
        if field_name == "latency_ms" and float(latest_val) < max(50.0, base_med * 1.6):
            triggered = False
        if field_name == "error_rate_pct" and float(latest_val) < 1.0:
            triggered = False
        if field_name == "cpu_pct" and float(latest_val) < 20.0:
            triggered = False

        if triggered:
            severity = "critical" if abs(z) >= 6.0 and default_sev == "high" else default_sev
            confidence = round(min(0.98, 0.55 + 0.43 * (1.0 - math.exp(-abs(z) / 4.0))), 2)
            detected.append(
                {
                    "metric_name": field_name,
                    "severity": severity,
                    "observed_value": round(float(latest_val), 3),
                    "baseline_value": base_med,
                    "z_score": z,
                    "confidence": confidence,
                    "reason": (
                        f"{label}: observed {latest_val:.2f} vs rolling median {base_med:.2f} "
                        f"(robust z-score {z:+.2f}, sigma={sigma:.2f}, n={len(hist_vals)})."
                    ),
                    "evidence": {
                        "sample_count": len(hist_vals),
                        "baseline_median": base_med,
                        "robust_sigma": sigma,
                        "recorded_at": latest.recorded_at.isoformat(),
                    },
                }
            )

    for item in detected:
        ANOMALIES_DETECTED_TOTAL.labels(severity=item["severity"]).inc()
        existing = db.scalar(
            select(Alert).where(
                Alert.service_id == svc.id,
                Alert.alert_type == "anomaly",
                Alert.metric_name == item["metric_name"],
                Alert.status == "open",
            )
        )
        if existing is None:
            db.add(
                Alert(
                    project_id=svc.project_id,
                    service_id=svc.id,
                    alert_type="anomaly",
                    severity=item["severity"],
                    status="open",
                    title=f"[Anomaly] {svc.name}: {item['metric_name']} ({item['z_score']:+.2f}σ)",
                    description=item["reason"],
                    metric_name=item["metric_name"],
                    observed_value=item["observed_value"],
                    baseline_value=item["baseline_value"],
                    z_score=item["z_score"],
                    confidence=item["confidence"],
                    evidence_json=item["evidence"],
                )
            )
        else:
            existing.observed_value = item["observed_value"]
            existing.z_score = item["z_score"]
            existing.confidence = item["confidence"]
            existing.description = item["reason"]
            existing.evidence_json = item["evidence"]

    auto_incident_id: int | None = None
    severe_anomalies = [d for d in detected if d["severity"] in {"high", "critical"}]
    if severe_anomalies:
        existing_inc = db.scalar(
            select(Incident).where(
                Incident.service_id == svc.id,
                Incident.status.in_(["open", "investigated"]),
            )
        )
        if existing_inc is None:
            active_sim = db.scalar(
                select(SimulationRun).where(
                    SimulationRun.service_id == svc.id,
                    SimulationRun.status == "active",
                )
            )
            top = severe_anomalies[0]
            inc = Incident(
                project_id=svc.project_id,
                service_id=svc.id,
                title=f"[Auto-Detected] {svc.name}: {top['metric_name']} anomaly ({top['z_score']:+.2f}σ)",
                severity=top["severity"],
                status="open",
                summary=top["reason"],
                is_simulation_related=active_sim is not None,
            )
            db.add(inc)
            db.flush()
            auto_incident_id = inc.id

    db.commit()
    return {
        "service_id": svc.id,
        "service_slug": svc.slug,
        "status": "analyzed",
        "samples_available": len(samples),
        "samples_required": required,
        "anomalies": detected,
        "auto_incident_id": auto_incident_id,
    }


async def run_project_anomaly_sweep(db: Session, project_id: int) -> list[dict[str, Any]]:
    services = list(db.scalars(select(Service).where(Service.project_id == project_id).order_by(Service.id)))
    results = [detect_anomalies_for_service(db, svc) for svc in services]
    total_anomalies = sum(len(r["anomalies"]) for r in results)
    if total_anomalies > 0:
        await ws_manager.broadcast(
            project_id,
            "anomaly_sweep",
            {"total_anomalies": total_anomalies, "timestamp": datetime.now(UTC).isoformat()},
        )
    return results
