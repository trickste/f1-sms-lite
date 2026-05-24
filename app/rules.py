from typing import Optional

CATEGORY_RULES: dict[str, list[str]] = {
    "Food & Drinks": ["zomato", "swiggy", "behrouz", "biryani", "restaurant", "food", "dominos", "mcdonald"],
    "Transport": ["uber", "ola", "rapido", "metro", "irctc", "railway", "nammayatri"],
    "Shopping": ["amazon", "flipkart", "myntra", "nykaa", "boat", "croma", "ajio", "meesho"],
    "Utility Bills": ["jio", "vi", "vodafone", "airtel", "bsnl", "recharge", "broadband", "electricity", "fibernet", "gas bill", "water bill"],
    "Investment": ["groww", "zerodha", "nse", "bse", "5paisa", "mutual fund", "securities bal", "fund bal", "nextbillion"],
    "Insurance": ["acko", "insurance", "policy", "lic", "hdfc life", "icici lombard", "policybazaar"],
    "Medical": ["apollo", "pharmacy", "1mg", "pharmeasy", "hospital", "clinic", "practo", "netmeds"],
    "Entertainment": ["hotstar", "netflix", "spotify", "bookmyshow", "pvr", "prime video"],
    "Education": ["byjus", "unacademy", "coursera", "udemy", "school fees", "college fees"],
    "Loan": ["loan", "emi", "disbursed", "bajaj finance"],
    "Refund": ["refund", "reversal"],
    "BNPL": ["simpl"],
    "Gaming / Fantasy": ["dream11", "my11circle", "gamezy", "mpl"],
}


def apply_category_rules(text: str) -> Optional[str]:
    lowered = (text or "").lower()
    for category, keywords in CATEGORY_RULES.items():
        if any(keyword in lowered for keyword in keywords):
            return category
    return None
