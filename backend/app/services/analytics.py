"""Cost and Performance Optimizer analytics service (Module 7)."""

import math
from typing import Any

from sqlalchemy import desc, select
from sqlalchemy.orm import Session

from app.db.models import BenchmarkRun, MetricSample, Project, Service


def _percentile(sorted_vals: list[float], pct: float) -> float | None:
    if not sorted_vals:
        return None
    if len(sorted_vals) == 1:
        return round(sorted_vals[0], 2)
    idx = (len(sorted_vals) - 1) * (pct / 100.0)
    lo = math.floor(idx)
    hi = math.ceil(idx)
    if lo == hi:
        return round(sorted_vals[int(idx)], 2)
    frac = idx - lo
    return round(sorted_vals[lo] * (1.0 - frac) + sorted_vals[hi] * frac, 2)


def compute_project_analytics(db: Session, project: Project, sample_limit: int = 300) -> dict[str, Any]:
    services = list(db.scalars(select(Service).where(Service.project_id == project.id).order_by(Service.id)))
    service_stats: list[dict[str, Any]] = []
    recommendations: list[dict[str, Any]] = []

    all_latencies: list[float] = []
    all_errors: list[float] = []
    all_up: list[bool] = []
    total_est_hourly_usd = 0.0
    any_resource_data = False

    for svc in services:
        samples = list(
            db.scalars(
                select(MetricSample)
                .where(MetricSample.service_id == svc.id)
                .order_by(desc(MetricSample.recorded_at), desc(MetricSample.id))
                .limit(sample_limit)
            )
        )
        if not samples:
            service_stats.append(
                {
                    "service_id": svc.id,
                    "service_slug": svc.slug,
                    "service_name": svc.name,
                    "sample_count": 0,
                    "availability_pct": None,
                    "p50_latency_ms": None,
                    "p95_latency_ms": None,
                    "p99_latency_ms": None,
                    "avg_error_rate_pct": None,
                    "avg_throughput_rps": None,
                    "avg_cpu_pct": None,
                    "avg_memory_mb": None,
                    "estimated_hourly_cost_usd": None,
                }
            )
            continue

        lats = sorted(s.latency_ms for s in samples if s.latency_ms is not None)
        errs = [s.error_rate_pct for s in samples if s.error_rate_pct is not None]
        rps_vals = [s.throughput_rps for s in samples if s.throughput_rps is not None]
        cpus = [s.cpu_pct for s in samples if s.cpu_pct is not None]
        mems = [s.memory_mb for s in samples if s.memory_mb is not None]
        ups = [s.is_up for s in samples]

        all_latencies.extend(lats)
        all_errors.extend(errs)
        all_up.extend(ups)

        avail_pct = round((sum(1 for u in ups if u) / len(ups)) * 100.0, 2)
        avg_cpu = round(sum(cpus) / len(cpus), 2) if cpus else None
        avg_mem = round(sum(mems) / len(mems), 2) if mems else None
        avg_err = round(sum(errs) / len(errs), 2) if errs else None
        avg_rps = round(sum(rps_vals) / len(rps_vals), 3) if rps_vals else None

        est_hourly: float | None = None
        if avg_cpu is not None or avg_mem is not None:
            any_resource_data = True
            cpu_cost = ((avg_cpu or 0.0) / 100.0) * project.cpu_hourly_rate_usd
            mem_cost = ((avg_mem or 0.0) / 1024.0) * project.mem_gb_hourly_rate_usd
            est_hourly = round(cpu_cost + mem_cost, 5)
            total_est_hourly_usd += est_hourly

        p95 = _percentile(lats, 95)
        service_stats.append(
            {
                "service_id": svc.id,
                "service_slug": svc.slug,
                "service_name": svc.name,
                "sample_count": len(samples),
                "availability_pct": avail_pct,
                "p50_latency_ms": _percentile(lats, 50),
                "p95_latency_ms": p95,
                "p99_latency_ms": _percentile(lats, 99),
                "avg_error_rate_pct": avg_err,
                "avg_throughput_rps": avg_rps,
                "avg_cpu_pct": avg_cpu,
                "avg_memory_mb": avg_mem,
                "estimated_hourly_cost_usd": est_hourly,
            }
        )

        # Data-driven efficiency recommendations (no fabricated savings claims)
        if avg_cpu is not None and avg_cpu < 10.0 and len(samples) >= 5:
            recommendations.append(
                {
                    "service_slug": svc.slug,
                    "category": "right_sizing",
                    "severity": "info",
                    "message": (
                        f"{svc.slug} averaged {avg_cpu}% CPU across {len(samples)} samples; "
                        "candidate for smaller compute profile or scale-to-zero during idle windows."
                    ),
                }
            )
        if p95 is not None and p95 > svc.latency_threshold_ms:
            recommendations.append(
                {
                    "service_slug": svc.slug,
                    "category": "latency_slo",
                    "severity": "warning",
                    "message": (
                        f"{svc.slug} P95 latency ({p95} ms) exceeds threshold ({svc.latency_threshold_ms} ms); "
                        "investigate downstream calls or add caching."
                    ),
                }
            )
        if avail_pct < 99.0:
            recommendations.append(
                {
                    "service_slug": svc.slug,
                    "category": "reliability",
                    "severity": "high",
                    "message": f"{svc.slug} measured availability is {avail_pct}% across {len(samples)} samples.",
                }
            )

    all_latencies.sort()
    latest_benchmark = db.scalar(
        select(BenchmarkRun)
        .where(BenchmarkRun.project_id == project.id)
        .order_by(desc(BenchmarkRun.created_at))
        .limit(1)
    )

    return {
        "project_id": project.id,
        "summary": {
            "total_samples": len(all_up),
            "availability_pct": round((sum(1 for u in all_up if u) / len(all_up)) * 100.0, 2) if all_up else None,
            "p50_latency_ms": _percentile(all_latencies, 50),
            "p95_latency_ms": _percentile(all_latencies, 95),
            "p99_latency_ms": _percentile(all_latencies, 99),
            "avg_error_rate_pct": round(sum(all_errors) / len(all_errors), 2) if all_errors else None,
        },
        "cost_estimation": {
            "billing_data_available": False,
            "pricing_basis": "ESTIMATED_FROM_USER_SUPPLIED_RATES",
            "cpu_hourly_rate_usd": project.cpu_hourly_rate_usd,
            "mem_gb_hourly_rate_usd": project.mem_gb_hourly_rate_usd,
            "estimated_hourly_total_usd": round(total_est_hourly_usd, 5) if any_resource_data else None,
            "estimated_monthly_total_usd": round(total_est_hourly_usd * 730.0, 2) if any_resource_data else None,
            "disclaimer": (
                "Cloud billing APIs are not connected; monetary figures are estimates computed from measured "
                "CPU/memory consumption and user-supplied hourly unit rates, not invoiced cloud savings."
            ),
        },
        "services": service_stats,
        "recommendations": recommendations,
        "latest_benchmark_comparison": latest_benchmark.comparison_json if latest_benchmark else None,
    }
