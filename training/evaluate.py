from __future__ import annotations

import argparse
import json
from pathlib import Path

import joblib
import pandas as pd
from sklearn.metrics import accuracy_score, classification_report, confusion_matrix, f1_score
from sklearn.model_selection import train_test_split

import sys
ROOT_DIR = Path(__file__).resolve().parents[1]
if str(ROOT_DIR) not in sys.path:
    sys.path.insert(0, str(ROOT_DIR))

from app.model_registry import RUNS_DIR, get_active_model_metadata  # noqa: E402


def _artifact_paths_for_run(run_id: str | None):
    if run_id:
        base = RUNS_DIR / run_id
    else:
        base = Path("models")
    return base / "category_model.joblib", base / "vectorizer.joblib", base / "label_encoder.joblib"


def evaluate(input_path: str, run_id: str | None = None):
    model_path, vectorizer_path, label_encoder_path = _artifact_paths_for_run(run_id)
    if not model_path.exists():
        raise FileNotFoundError(f"Model artifact not found: {model_path}")

    model = joblib.load(model_path)
    vectorizer = joblib.load(vectorizer_path)
    label_encoder = joblib.load(label_encoder_path)

    df = pd.read_csv(input_path)
    df = df[df["category"].notna()].copy()
    counts = df["category"].value_counts()
    df = df[df["category"].isin(counts[counts >= 2].index)].copy()
    df["senderAddress"] = df["senderAddress"].fillna("").astype(str)
    df["clean_text"] = df["clean_text"].fillna("").astype(str)
    df["model_input"] = df["senderAddress"] + " " + df["clean_text"]

    # Keep only categories known to this label encoder.
    df = df[df["category"].isin(label_encoder.classes_)]
    X = df["model_input"]
    y = label_encoder.transform(df["category"])

    y_counts = pd.Series(y).value_counts()
    stratify = y if len(y_counts) > 1 and y_counts.min() >= 2 else None
    _, X_test, _, y_test = train_test_split(X, y, test_size=0.2, random_state=42, stratify=stratify)

    X_test_vec = vectorizer.transform(X_test)
    preds = model.predict(X_test_vec)

    print("Active model metadata:")
    print(json.dumps(get_active_model_metadata(), indent=2))
    print("\nAccuracy:", round(accuracy_score(y_test, preds), 4))
    labels_for_metrics = list(range(len(label_encoder.classes_)))
    print("Macro F1:", round(f1_score(y_test, preds, average="macro", labels=labels_for_metrics, zero_division=0), 4))
    print("Weighted F1:", round(f1_score(y_test, preds, average="weighted", labels=labels_for_metrics, zero_division=0), 4))
    print("\nClassification Report:")
    print(classification_report(y_test, preds, labels=labels_for_metrics, target_names=label_encoder.classes_, zero_division=0))
    print("\nConfusion Matrix:")
    print(confusion_matrix(y_test, preds, labels=labels_for_metrics))


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--input", default="data/labelled_sms.csv")
    parser.add_argument("--run-id", default=None, help="Evaluate a specific registered run. Defaults to active root model.")
    args = parser.parse_args()
    evaluate(args.input, args.run_id)


if __name__ == "__main__":
    main()
