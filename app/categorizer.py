from app.cleaner import clean_text
from app.detector import detect_message_type
from app.extractor import extract_transaction_fields
from app.model_loader import get_model_version, predict_category
from app.rules import apply_category_rules

CONFIDENCE_THRESHOLD = 0.60
COST_UNITS = {
    "rule_filter": 0.05,
    "rule": 0.10,
    "model": 1.00,
    "fallback": 1.50,
}


def categorize_sms(sender: str, text: str) -> dict:
    cleaned = clean_text(text)
    message_type = detect_message_type(cleaned)

    if message_type != "transaction":
        return {
            "is_transaction": False,
            "message_type": message_type,
            "amount": None,
            "direction": "unknown",
            "merchant": None,
            "payment_mode": "Unknown",
            "bank": None,
            "category": "Non Transaction",
            "confidence": 1.0,
            "source": "rule_filter",
            "estimated_cost_units": COST_UNITS["rule_filter"],
            "model_version": get_model_version(),
        }

    extracted = extract_transaction_fields(text, sender)
    rule_category = apply_category_rules(cleaned)

    if rule_category:
        return {
            "is_transaction": True,
            "message_type": "transaction",
            **extracted,
            "category": rule_category,
            "confidence": 0.97,
            "source": "rule",
            "estimated_cost_units": COST_UNITS["rule"],
            "model_version": get_model_version(),
        }

    model_category, confidence = predict_category(sender, cleaned)

    if confidence < CONFIDENCE_THRESHOLD or model_category in ["Unknown", "Non Transaction"]:
        return {
            "is_transaction": True,
            "message_type": "transaction",
            **extracted,
            "category": "Unknown",
            "confidence": confidence,
            "source": "fallback",
            "reason": "low_confidence_or_unknown_category",
            "estimated_cost_units": COST_UNITS["fallback"],
            "model_version": get_model_version(),
        }

    return {
        "is_transaction": True,
        "message_type": "transaction",
        **extracted,
        "category": model_category,
        "confidence": confidence,
        "source": "model",
        "estimated_cost_units": COST_UNITS["model"],
        "model_version": get_model_version(),
    }
