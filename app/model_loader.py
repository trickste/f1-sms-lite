from pathlib import Path
from typing import Tuple
import joblib
import numpy as np
from app.model_registry import get_active_model_metadata

BASE_DIR = Path(__file__).resolve().parents[1]
MODEL_PATH = BASE_DIR / "models" / "category_model.joblib"
VECTORIZER_PATH = BASE_DIR / "models" / "vectorizer.joblib"
LABEL_ENCODER_PATH = BASE_DIR / "models" / "label_encoder.joblib"

_model = None
_vectorizer = None
_label_encoder = None


def get_model_version() -> str:
    active = get_active_model_metadata()
    return active.get("model_version") or active.get("run_id") or "f1-sms-lite-v1"


# Backward-compatible constant used by older imports.
MODEL_VERSION = get_model_version()


def unload_model_artifacts() -> None:
    """Clear in-memory model cache after switching the active model."""
    global _model, _vectorizer, _label_encoder
    _model = None
    _vectorizer = None
    _label_encoder = None


def load_model_artifacts():
    global _model, _vectorizer, _label_encoder
    if _model is not None:
        return _model, _vectorizer, _label_encoder
    if not MODEL_PATH.exists() or not VECTORIZER_PATH.exists() or not LABEL_ENCODER_PATH.exists():
        return None, None, None
    _model = joblib.load(MODEL_PATH)
    _vectorizer = joblib.load(VECTORIZER_PATH)
    _label_encoder = joblib.load(LABEL_ENCODER_PATH)
    return _model, _vectorizer, _label_encoder


def is_model_available() -> bool:
    model, vectorizer, label_encoder = load_model_artifacts()
    return model is not None and vectorizer is not None and label_encoder is not None


def predict_category(sender: str, clean_text: str) -> Tuple[str, float]:
    model, vectorizer, label_encoder = load_model_artifacts()
    if model is None or vectorizer is None or label_encoder is None:
        return "Unknown", 0.0

    model_input = f"{sender or ''} {clean_text or ''}"
    vector = vectorizer.transform([model_input])

    if hasattr(model, "predict_proba"):
        probabilities = model.predict_proba(vector)[0]
        class_index = int(np.argmax(probabilities))
        confidence = float(probabilities[class_index])
    else:
        class_index = int(model.predict(vector)[0])
        confidence = 0.5

    category = str(label_encoder.inverse_transform([class_index])[0])
    return category, round(confidence, 4)
