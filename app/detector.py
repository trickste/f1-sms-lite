import re

OTP_PATTERNS = [
    r"\botp\b", r"one time password", r"verification code", r"login code",
    r"two-factor authentication", r"2fa", r"do not share", r"don't share", r"valid for \d+ minutes",
]
SECURITY_PATTERNS = [
    r"login detected", r"new device", r"registration .* started", r"successfully registered",
    r"if it was not you", r"if this is not you", r"report fraud", r"activated", r"biometric authentication",
]
PROMO_PATTERNS = [
    r"\boffer\b", r"\bdiscount\b", r"\bcashback\b", r"\bwin\b", r"\bbonus\b",
    r"\bsale\b", r"recharge now", r"apply now", r"limited period", r"price drop",
    r"claim now", r"download .* app", r"prize pool", r"entry fee",
]
SERVICE_PATTERNS = [
    r"data quota", r"validity", r"plan details", r"update your email", r"invoice emailed", r"service .* overdue",
]
TRANSACTION_PATTERNS = [
    r"\bdebited\b", r"\bcredited\b", r"\bcharged\b", r"\bpaid\b", r"\breceived rs\b",
    r"\brs\.?\s?[0-9,]+(?:\.\d{1,2})?\s+received\b", r"\bspent\b", r"\bwithdrawn\b",
    r"\btransferred\b", r"\brefund\b", r"\breversal\b", r"\bsettle to your bank\b",
    r"\bsettled to your bank\b", r"\bnach dr\b", r"\bupi ref\b", r"\bvpa\b",
    r"\ba/c\b", r"\baccount\b.*\bdebited\b", r"\baccount\b.*\bcredited\b",
]


def _matches_any(patterns: list[str], text: str) -> bool:
    return any(re.search(pattern, text, flags=re.IGNORECASE) for pattern in patterns)


def has_amount(text: str) -> bool:
    return bool(re.search(r"(?:rs\.?|inr|₹)\s?[0-9,]+(?:\.\d{1,2})?", text, flags=re.IGNORECASE))


def detect_message_type(text: str) -> str:
    """Rule-based message type detection."""
    lowered = (text or "").lower()
    transaction_signal = _matches_any(TRANSACTION_PATTERNS, lowered)
    amount_signal = has_amount(lowered)
    strong_financial_context = any(
        token in lowered for token in [
            "debited", "credited", "charged", "paid", "upi ref", "vpa", "a/c", "account",
            "refund", "reversal", "nach dr",
        ]
    )

    if transaction_signal and (amount_signal or strong_financial_context):
        if _matches_any(PROMO_PATTERNS, lowered) and not any(
            token in lowered for token in ["debited", "credited", "charged", "paid", "refund", "reversal"]
        ):
            return "promotion"
        return "transaction"

    if _matches_any(OTP_PATTERNS, lowered):
        return "otp"
    if _matches_any(SECURITY_PATTERNS, lowered):
        return "security_alert"
    if _matches_any(PROMO_PATTERNS, lowered):
        return "promotion"
    if _matches_any(SERVICE_PATTERNS, lowered):
        return "service_alert"
    return "unknown"
