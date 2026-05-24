from __future__ import annotations

from collections import Counter, deque
from statistics import mean
from threading import Lock
from typing import Any, Dict, List

MAX_EVENTS = 500
_events = deque(maxlen=MAX_EVENTS)
_lock = Lock()


def record_prediction(event: Dict[str, Any]) -> None:
    """Store lightweight in-memory metrics for demo observability.

    This is intentionally simple for the interview project. In production, these
    events should go to CloudWatch/X-Ray/Grafana/Prometheus or a data warehouse.
    """
    safe_event = {
        "is_transaction": event.get("is_transaction"),
        "message_type": event.get("message_type"),
        "category": event.get("category"),
        "source": event.get("source"),
        "confidence": event.get("confidence"),
        "estimated_cost_units": event.get("estimated_cost_units", 0),
        "latency_ms": event.get("latency_ms", 0),
        "model_version": event.get("model_version"),
    }
    with _lock:
        _events.append(safe_event)


def get_events() -> List[Dict[str, Any]]:
    with _lock:
        return list(_events)


def build_summary() -> Dict[str, Any]:
    events = get_events()
    if not events:
        return {
            "total_requests": 0,
            "message": "No requests recorded yet. Call /sms/categorize or /sms/categorize/batch first.",
        }

    sources = Counter(e.get("source") for e in events)
    categories = Counter(e.get("category") for e in events)
    message_types = Counter(e.get("message_type") for e in events)
    latencies = [float(e.get("latency_ms") or 0) for e in events]
    costs = [float(e.get("estimated_cost_units") or 0) for e in events]
    confidences = [float(e.get("confidence") or 0) for e in events]
    low_confidence_events = [e for e in events if float(e.get("confidence") or 0) < 0.60]

    sorted_latencies = sorted(latencies)

    def percentile(values: list[float], pct: float) -> float:
        if not values:
            return 0.0
        index = min(len(values) - 1, int(round((pct / 100) * (len(values) - 1))))
        return round(values[index], 3)

    model_calls = sources.get("model", 0) + sources.get("fallback", 0)
    avoided_model_calls = sources.get("rule_filter", 0) + sources.get("rule", 0)

    return {
        "total_requests": len(events),
        "transaction_requests": sum(1 for e in events if e.get("is_transaction") is True),
        "non_transaction_requests": sum(1 for e in events if e.get("is_transaction") is False),
        "source_distribution": dict(sources),
        "category_distribution": dict(categories),
        "message_type_distribution": dict(message_types),
        "latency_ms": {
            "avg": round(mean(latencies), 3),
            "p50": percentile(sorted_latencies, 50),
            "p95": percentile(sorted_latencies, 95),
            "max": round(max(latencies), 3),
        },
        "cost_units": {
            "total": round(sum(costs), 3),
            "avg_per_request": round(mean(costs), 3),
        },
        "confidence": {
            "avg": round(mean(confidences), 3),
            "low_confidence_count": len(low_confidence_events),
            "low_confidence_rate": round(len(low_confidence_events) / len(events), 3),
        },
        "cost_aware_routing": {
            "model_calls": model_calls,
            "avoided_model_calls": avoided_model_calls,
            "avoided_model_call_rate": round(avoided_model_calls / len(events), 3),
        },
        "recent_events": events[-10:],
    }


def reset_metrics() -> None:
    with _lock:
        _events.clear()
