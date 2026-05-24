from __future__ import annotations

import json
import shutil
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Dict, List, Optional

BASE_DIR = Path(__file__).resolve().parents[1]
MODELS_DIR = BASE_DIR / "models"
RUNS_DIR = MODELS_DIR / "runs"
REGISTRY_PATH = MODELS_DIR / "registry.jsonl"
ACTIVE_MODEL_PATH = MODELS_DIR / "active_model.json"

MODEL_FILES = {
    "model": "category_model.joblib",
    "vectorizer": "vectorizer.joblib",
    "label_encoder": "label_encoder.joblib",
}


def _ensure_dirs() -> None:
    MODELS_DIR.mkdir(parents=True, exist_ok=True)
    RUNS_DIR.mkdir(parents=True, exist_ok=True)


def read_json(path: Path, default: Any = None) -> Any:
    if not path.exists():
        return default
    try:
        return json.loads(path.read_text(encoding="utf-8"))
    except json.JSONDecodeError:
        return default


def write_json(path: Path, data: Any) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(data, indent=2, ensure_ascii=False), encoding="utf-8")


def append_registry_record(record: Dict[str, Any]) -> None:
    _ensure_dirs()
    record = dict(record)
    record.setdefault("registered_at", datetime.now(timezone.utc).isoformat())
    with REGISTRY_PATH.open("a", encoding="utf-8") as f:
        f.write(json.dumps(record, ensure_ascii=False) + "\n")


def list_model_runs() -> List[Dict[str, Any]]:
    runs: List[Dict[str, Any]] = []

    # Prefer metrics.json from run folders because it has the richest metadata.
    if RUNS_DIR.exists():
        for metrics_path in sorted(RUNS_DIR.glob("*/metrics.json")):
            metadata = read_json(metrics_path, default={}) or {}
            if metadata:
                runs.append(metadata)

    # Fallback to registry.jsonl if run folders are not present.
    if not runs and REGISTRY_PATH.exists():
        with REGISTRY_PATH.open("r", encoding="utf-8") as f:
            for line in f:
                line = line.strip()
                if line:
                    try:
                        runs.append(json.loads(line))
                    except json.JSONDecodeError:
                        continue

    active = get_active_model_metadata()
    active_run_id = active.get("run_id") if active else None
    for run in runs:
        run["is_active"] = bool(active_run_id and run.get("run_id") == active_run_id)

    return sorted(runs, key=lambda item: item.get("created_at", ""), reverse=True)


def get_active_model_metadata() -> Dict[str, Any]:
    active = read_json(ACTIVE_MODEL_PATH, default={}) or {}
    if active:
        return active

    # Backward-compatible fallback for the first demo version.
    root_model = MODELS_DIR / MODEL_FILES["model"]
    if root_model.exists():
        return {
            "run_id": "legacy-active-model",
            "model_version": "f1-sms-lite-v1",
            "model_type": "TF-IDF + Logistic Regression",
            "note": "Legacy active model without registry metadata.",
        }
    return {}


def calculate_recommendation_score(run: Dict[str, Any]) -> float:
    """A simple cost-quality score for comparing demo models.

    This is not a universal ML metric. It intentionally combines model quality,
    latency, model size, and estimated inference cost to illustrate production-aware
    model selection.
    """
    metrics = run.get("metrics", {})
    benchmark = run.get("benchmark", {})
    artifacts = run.get("artifacts", {})

    weighted_f1 = float(metrics.get("weighted_f1", 0.0) or 0.0)
    macro_f1 = float(metrics.get("macro_f1", 0.0) or 0.0)
    avg_latency_ms = float(benchmark.get("avg_latency_ms", 0.0) or 0.0)
    model_size_mb = float(artifacts.get("total_size_mb", 0.0) or 0.0)
    estimated_cost = float(benchmark.get("estimated_cost_per_1000_predictions", 0.0) or 0.0)

    quality = 0.65 * weighted_f1 + 0.35 * macro_f1
    latency_penalty = min(avg_latency_ms / 100.0, 1.0) * 0.10
    size_penalty = min(model_size_mb / 50.0, 1.0) * 0.05
    cost_penalty = min(estimated_cost / 10.0, 1.0) * 0.10

    return round(max(quality - latency_penalty - size_penalty - cost_penalty, 0.0), 4)


def model_comparison() -> Dict[str, Any]:
    runs = list_model_runs()
    for run in runs:
        run["recommendation_score"] = calculate_recommendation_score(run)

    recommended = None
    if runs:
        recommended = max(runs, key=lambda item: item.get("recommendation_score", 0.0))

    return {
        "active_model": get_active_model_metadata(),
        "recommended_model": recommended,
        "runs": runs,
        "selection_note": (
            "Recommendation score combines weighted F1, macro F1, latency, model size, "
            "and estimated cost. In production, this should be reviewed with product and ML priorities."
        ),
    }


def activate_model_run(run_id: str) -> Dict[str, Any]:
    _ensure_dirs()
    run_dir = RUNS_DIR / run_id
    if not run_dir.exists():
        raise FileNotFoundError(f"Model run not found: {run_id}")

    metrics = read_json(run_dir / "metrics.json", default={}) or {}
    for filename in MODEL_FILES.values():
        source = run_dir / filename
        if not source.exists():
            raise FileNotFoundError(f"Missing artifact {filename} for run {run_id}")
        shutil.copy2(source, MODELS_DIR / filename)

    active_metadata = {
        "run_id": run_id,
        "activated_at": datetime.now(timezone.utc).isoformat(),
        "model_version": metrics.get("model_version", run_id),
        "model_type": metrics.get("model", {}).get("model_type", "unknown"),
        "metrics": metrics.get("metrics", {}),
        "benchmark": metrics.get("benchmark", {}),
        "artifacts": metrics.get("artifacts", {}),
    }
    write_json(ACTIVE_MODEL_PATH, active_metadata)
    return active_metadata
