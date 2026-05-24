from __future__ import annotations

import argparse
import json
import shutil
import time
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Dict, Optional, Tuple

import joblib
import pandas as pd
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.linear_model import LogisticRegression, SGDClassifier
from sklearn.metrics import accuracy_score, classification_report, confusion_matrix, f1_score
from sklearn.model_selection import train_test_split
from sklearn.preprocessing import LabelEncoder

# Allow running as `python training/train.py` from project root.
import sys
ROOT_DIR = Path(__file__).resolve().parents[1]
if str(ROOT_DIR) not in sys.path:
    sys.path.insert(0, str(ROOT_DIR))

from app.model_registry import (  # noqa: E402
    MODEL_FILES,
    RUNS_DIR,
    activate_model_run,
    append_registry_record,
    write_json,
)


def _artifact_size_mb(paths: list[Path]) -> float:
    total_bytes = sum(path.stat().st_size for path in paths if path.exists())
    return round(total_bytes / (1024 * 1024), 4)


def _safe_classification_report(y_test, preds, label_encoder) -> Dict[str, Any]:
    labels = list(range(len(label_encoder.classes_)))
    return classification_report(
        y_test,
        preds,
        labels=labels,
        target_names=label_encoder.classes_,
        zero_division=0,
        output_dict=True,
    )


def _build_model(model_kind: str, c_value: float):
    if model_kind == "logistic_regression":
        return LogisticRegression(max_iter=1500, class_weight="balanced", solver="lbfgs", C=c_value)
    if model_kind == "sgd_log_loss":
        return SGDClassifier(loss="log_loss", class_weight="balanced", max_iter=1500, random_state=42)
    raise ValueError(f"Unsupported model_kind: {model_kind}")


def train(
    input_path: str,
    models_dir: str = "models",
    run_name: Optional[str] = None,
    model_kind: str = "logistic_regression",
    max_features: int = 7000,
    ngram_max: int = 2,
    min_df: int = 1,
    c_value: float = 1.0,
    activate: bool = True,
) -> Dict[str, Any]:
    start_time = time.perf_counter()
    df = pd.read_csv(input_path)
    required_columns = {"senderAddress", "clean_text", "category"}
    missing = required_columns - set(df.columns)
    if missing:
        raise ValueError(f"Missing columns {missing}. Run training/weak_label.py first.")

    df = df[df["category"].notna()].copy()
    df["senderAddress"] = df["senderAddress"].fillna("").astype(str)
    df["clean_text"] = df["clean_text"].fillna("").astype(str)

    # Remove tiny classes because stratified split and useful metrics need at least 2 examples.
    counts = df["category"].value_counts()
    valid_categories = counts[counts >= 2].index
    df = df[df["category"].isin(valid_categories)].copy()

    if len(df) < 10:
        raise ValueError("Not enough labelled rows to train. Add more data or relax weak-label rules.")

    df["model_input"] = df["senderAddress"] + " " + df["clean_text"]
    X = df["model_input"]
    y = df["category"]

    label_encoder = LabelEncoder()
    y_encoded = label_encoder.fit_transform(y)
    y_counts = pd.Series(y_encoded).value_counts()
    stratify = y_encoded if len(y_counts) > 1 and y_counts.min() >= 2 else None

    X_train, X_test, y_train, y_test = train_test_split(
        X, y_encoded, test_size=0.2, random_state=42, stratify=stratify
    )

    vectorizer = TfidfVectorizer(
        max_features=max_features,
        ngram_range=(1, ngram_max),
        min_df=min_df,
        sublinear_tf=True,
    )
    X_train_vec = vectorizer.fit_transform(X_train)
    X_test_vec = vectorizer.transform(X_test)

    model = _build_model(model_kind=model_kind, c_value=c_value)
    model.fit(X_train_vec, y_train)
    preds = model.predict(X_test_vec)

    accuracy = accuracy_score(y_test, preds)
    labels_for_metrics = list(range(len(label_encoder.classes_)))
    macro_f1 = f1_score(y_test, preds, average="macro", labels=labels_for_metrics, zero_division=0)
    weighted_f1 = f1_score(y_test, preds, average="weighted", labels=labels_for_metrics, zero_division=0)
    report = _safe_classification_report(y_test, preds, label_encoder)
    cm = confusion_matrix(y_test, preds, labels=labels_for_metrics)

    # Lightweight inference benchmark.
    sample_texts = list(X_test.head(min(100, len(X_test)))) or list(X.head(min(100, len(X))))
    bench_start = time.perf_counter()
    sample_vec = vectorizer.transform(sample_texts)
    _ = model.predict(sample_vec)
    bench_seconds = time.perf_counter() - bench_start
    avg_latency_ms = (bench_seconds / max(len(sample_texts), 1)) * 1000

    created_at = datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%SZ")
    run_slug = run_name or f"{model_kind}_tfidf_{max_features}_ng{ngram_max}"
    run_id = f"{created_at}_{run_slug}".replace(" ", "_").replace("/", "-")
    model_version = f"f1-sms-lite-{run_id}"

    run_dir = RUNS_DIR / run_id
    run_dir.mkdir(parents=True, exist_ok=True)

    model_path = run_dir / MODEL_FILES["model"]
    vectorizer_path = run_dir / MODEL_FILES["vectorizer"]
    label_encoder_path = run_dir / MODEL_FILES["label_encoder"]

    joblib.dump(model, model_path)
    joblib.dump(vectorizer, vectorizer_path)
    joblib.dump(label_encoder, label_encoder_path)

    artifact_paths = [model_path, vectorizer_path, label_encoder_path]
    total_size_mb = _artifact_size_mb(artifact_paths)
    training_seconds = time.perf_counter() - start_time

    # This is a demo estimate, not actual cloud billing.
    estimated_cost_per_1000 = round((avg_latency_ms / 1000.0) * 0.02 + (total_size_mb * 0.001), 6)

    metadata: Dict[str, Any] = {
        "run_id": run_id,
        "run_name": run_slug,
        "created_at": datetime.now(timezone.utc).isoformat(),
        "model_version": model_version,
        "dataset": {
            "input_path": input_path,
            "rows_total_after_filtering": int(len(df)),
            "train_rows": int(len(X_train)),
            "test_rows": int(len(X_test)),
            "class_distribution": {str(k): int(v) for k, v in df["category"].value_counts().to_dict().items()},
        },
        "model": {
            "model_type": model_kind,
            "vectorizer": "TfidfVectorizer",
            "max_features": max_features,
            "ngram_range": [1, ngram_max],
            "min_df": min_df,
            "c_value": c_value,
        },
        "metrics": {
            "accuracy": round(float(accuracy), 4),
            "macro_f1": round(float(macro_f1), 4),
            "weighted_f1": round(float(weighted_f1), 4),
        },
        "benchmark": {
            "sample_size": int(len(sample_texts)),
            "avg_latency_ms": round(float(avg_latency_ms), 4),
            "estimated_cost_per_1000_predictions": estimated_cost_per_1000,
            "training_seconds": round(float(training_seconds), 4),
        },
        "artifacts": {
            "run_dir": str(run_dir),
            "model_path": str(model_path),
            "vectorizer_path": str(vectorizer_path),
            "label_encoder_path": str(label_encoder_path),
            "total_size_mb": total_size_mb,
        },
        "notes": (
            "Demo run. Metrics are based on weak labels, so they should be used to compare experiments, "
            "not as production truth. Production labels should come from reviewed data and user corrections."
        ),
    }

    write_json(run_dir / "metrics.json", metadata)
    write_json(run_dir / "classification_report.json", report)
    pd.DataFrame(cm, index=label_encoder.classes_, columns=label_encoder.classes_).to_csv(run_dir / "confusion_matrix.csv")
    append_registry_record(metadata)

    if activate:
        # Copy the selected artifacts to root models/ for the FastAPI app.
        active = activate_model_run(run_id)
        metadata["activated"] = True
        metadata["active_model"] = active
    else:
        metadata["activated"] = False

    print("Accuracy:", metadata["metrics"]["accuracy"])
    print("Macro F1:", metadata["metrics"]["macro_f1"])
    print("Weighted F1:", metadata["metrics"]["weighted_f1"])
    print("Avg latency ms:", metadata["benchmark"]["avg_latency_ms"])
    print("Artifact size MB:", metadata["artifacts"]["total_size_mb"])
    print("Run ID:", run_id)
    print(f"\nSaved run artifacts to {run_dir.resolve()}")
    if activate:
        print("Activated this model for FastAPI serving.")
    print("\nClassification Report:")
    print(classification_report(y_test, preds, labels=labels_for_metrics, target_names=label_encoder.classes_, zero_division=0))

    return metadata


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--input", default="data/labelled_sms.csv")
    parser.add_argument("--models-dir", default="models")
    parser.add_argument("--run-name", default=None)
    parser.add_argument("--model-kind", default="logistic_regression", choices=["logistic_regression", "sgd_log_loss"])
    parser.add_argument("--max-features", type=int, default=7000)
    parser.add_argument("--ngram-max", type=int, default=2)
    parser.add_argument("--min-df", type=int, default=1)
    parser.add_argument("--c-value", type=float, default=1.0)
    parser.add_argument("--no-activate", action="store_true", help="Train and register, but do not make this the active served model.")
    args = parser.parse_args()
    train(
        input_path=args.input,
        models_dir=args.models_dir,
        run_name=args.run_name,
        model_kind=args.model_kind,
        max_features=args.max_features,
        ngram_max=args.ngram_max,
        min_df=args.min_df,
        c_value=args.c_value,
        activate=not args.no_activate,
    )


if __name__ == "__main__":
    main()
