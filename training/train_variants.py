from __future__ import annotations

import argparse
from pathlib import Path
import sys

ROOT_DIR = Path(__file__).resolve().parents[1]
if str(ROOT_DIR) not in sys.path:
    sys.path.insert(0, str(ROOT_DIR))

from training.train import train  # noqa: E402
from app.model_registry import model_comparison, activate_model_run  # noqa: E402


VARIANTS = [
    {
        "run_name": "cheap_unigram_lr",
        "model_kind": "logistic_regression",
        "max_features": 2500,
        "ngram_max": 1,
        "min_df": 1,
        "c_value": 0.8,
    },
    {
        "run_name": "balanced_bigram_lr",
        "model_kind": "logistic_regression",
        "max_features": 7000,
        "ngram_max": 2,
        "min_df": 1,
        "c_value": 1.0,
    },
    {
        "run_name": "larger_bigram_lr",
        "model_kind": "logistic_regression",
        "max_features": 12000,
        "ngram_max": 2,
        "min_df": 1,
        "c_value": 1.5,
    },
    {
        "run_name": "fast_sgd_log_loss",
        "model_kind": "sgd_log_loss",
        "max_features": 7000,
        "ngram_max": 2,
        "min_df": 1,
        "c_value": 1.0,
    },
]


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--input", default="data/labelled_sms.csv")
    parser.add_argument("--activate-recommended", action="store_true")
    args = parser.parse_args()

    for variant in VARIANTS:
        print("\n" + "=" * 80)
        print(f"Training variant: {variant['run_name']}")
        print("=" * 80)
        train(input_path=args.input, activate=False, **variant)

    comparison = model_comparison()
    recommended = comparison.get("recommended_model")
    if recommended:
        print("\nRecommended model:", recommended.get("run_id"))
        print("Recommendation score:", recommended.get("recommendation_score"))
        if args.activate_recommended:
            active = activate_model_run(recommended["run_id"])
            print("Activated recommended model:", active.get("run_id"))


if __name__ == "__main__":
    main()
