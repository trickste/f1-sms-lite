import re
from typing import Optional
from app.cleaner import compact_text

KNOWN_MERCHANTS = [
    "zomato", "swiggy", "uber", "ola", "rapido", "nammayatri", "paytm", "phonepe",
    "google pay", "gpay", "amazon", "flipkart", "myntra", "nykaa", "boat", "croma",
    "groww", "zerodha", "5paisa", "nse", "bse", "netflix", "hotstar", "spotify",
    "bookmyshow", "pvr", "jio", "airtel", "vi", "vodafone", "bsnl", "act fibernet",
    "apollo", "pharmeasy", "1mg", "netmeds", "practo", "acko", "lic", "hdfc life",
    "icici lombard", "policybazaar", "simpl", "bajaj finance", "byjus", "unacademy",
    "coursera", "udemy", "dream11", "my11circle", "gamezy", "mpl",
]

KNOWN_BANKS = [
    "indian bank", "icici bank", "hdfc bank", "kotak bank", "sbi", "axis bank",
    "paytm payments bank", "ppbl", "yes bank", "federal bank", "idfc first bank",
    "canara bank", "bank of baroda",
]


def extract_amount(text: Optional[str]) -> Optional[float]:
    text = compact_text(text).lower()
    patterns = [
        r"(?:rs\.?|rs|inr)\s*([0-9,]+(?:\.\d{1,2})?)",
        r"₹\s*([0-9,]+(?:\.\d{1,2})?)",
    ]
    for pattern in patterns:
        match = re.search(pattern, text, flags=re.IGNORECASE)
        if match:
            try:
                return float(match.group(1).replace(",", ""))
            except ValueError:
                return None
    return None


def extract_direction(text: Optional[str]) -> str:
    text = compact_text(text).lower()
    debit_words = ["debited", "charged", "paid", "spent", "withdrawn", "nach dr", "auto debit", "dr "]
    credit_words = ["credited", "received", "refund", "reversal", "settle to your bank", "settled to your bank", "cr "]
    if any(word in text for word in debit_words):
        return "debit"
    if any(word in text for word in credit_words):
        return "credit"
    return "unknown"


def extract_payment_mode(text: Optional[str]) -> str:
    text = compact_text(text).lower()
    if "simpl" in text:
        return "BNPL"
    if "upi" in text or "vpa" in text or "@ok" in text or "@ybl" in text or "@paytm" in text:
        return "UPI"
    if "card" in text:
        return "Card"
    if "imps" in text:
        return "IMPS"
    if "neft" in text:
        return "NEFT"
    if "nach" in text or "auto debit" in text:
        return "AutoDebit"
    if "paytm" in text or "wallet" in text:
        return "Wallet"
    return "Unknown"


def extract_bank(text: Optional[str], sender: Optional[str] = None) -> Optional[str]:
    combined = f"{text or ''} {sender or ''}".lower()
    for bank in KNOWN_BANKS:
        if bank in combined:
            return bank.title()
    sender = (sender or "").lower()
    sender_bank_map = {
        "indbnk": "Indian Bank", "icicib": "ICICI Bank", "kotakb": "Kotak Bank",
        "paytmb": "Paytm Payments Bank", "hdfcbk": "HDFC Bank", "sbi": "SBI", "axis": "Axis Bank",
    }
    for key, bank in sender_bank_map.items():
        if key in sender:
            return bank
    return None


def extract_merchant(text: Optional[str]) -> Optional[str]:
    raw = compact_text(text)
    lowered = raw.lower()
    for merchant in KNOWN_MERCHANTS:
        if merchant in lowered:
            return merchant.title()

    match = re.search(r"rs\.?\s*[0-9,]+(?:\.\d{1,2})?\s+on\s+([a-zA-Z0-9 &._-]+?)\s+(?:charged|paid|spent)", raw, re.IGNORECASE)
    if match:
        return match.group(1).strip().title()

    match = re.search(r"\bpaid\s+to\s+([a-zA-Z0-9._@-]+)", raw, re.IGNORECASE)
    if match:
        return match.group(1).strip()

    match = re.search(r"\bcredited\s+to\s+([a-zA-Z0-9._@-]+)", raw, re.IGNORECASE)
    if match:
        return match.group(1).strip()

    match = re.search(r"\bfrom\s+([a-zA-Z0-9 &._-]+?)\s+(?:on|ref|\.|$)", raw, re.IGNORECASE)
    if match:
        value = match.group(1).strip()
        if len(value) > 2:
            return value.title()
    return None


def extract_transaction_fields(text: Optional[str], sender: Optional[str] = None) -> dict:
    return {
        "amount": extract_amount(text),
        "direction": extract_direction(text),
        "merchant": extract_merchant(text),
        "payment_mode": extract_payment_mode(text),
        "bank": extract_bank(text, sender),
    }
