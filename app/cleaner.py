import re
from typing import Optional


def clean_text(text: Optional[str]) -> str:
    """Clean SMS text and mask common sensitive patterns."""
    if not isinstance(text, str):
        return ""

    text = text.lower().replace("₹", " rs ")
    text = re.sub(r"http\S+|www\S+|bit\.ly/\S+|wa\.me/\S+", " <url> ", text)
    text = re.sub(r"\b[a-z0-9._%+\-]{2,}@[a-z]{2,}\b", " <vpa> ", text)
    text = re.sub(r"\b(?:x{2,}|X{2,})\d{2,}\b", " <account> ", text, flags=re.IGNORECASE)
    text = re.sub(r"\ba/c\s*(?:no\.?)?\s*[xX\d]{4,}\b", " account <account> ", text)
    text = re.sub(r"\b\d{10}\b", " <phone> ", text)
    text = re.sub(r"rs\.?\s*", "rs ", text)
    text = re.sub(r"[^\w\s<>\.@:/+-]", " ", text)
    text = re.sub(r"\s+", " ", text).strip()
    return text


def compact_text(text: Optional[str]) -> str:
    """Light cleanup used for regex extraction from raw SMS text."""
    if not isinstance(text, str):
        return ""
    text = text.replace("₹", " Rs.")
    text = re.sub(r"\s+", " ", text).strip()
    return text
