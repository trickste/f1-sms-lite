from app.extractor import extract_amount, extract_direction, extract_payment_mode, extract_transaction_fields


def test_extract_amount():
    assert extract_amount("Your account is debited for Rs.299.00") == 299.00


def test_extract_direction_debit():
    assert extract_direction("Your account is debited for Rs.299.00") == "debit"


def test_extract_direction_credit():
    assert extract_direction("Received Rs.600.00 in your a/c") == "credit"


def test_extract_payment_mode_upi():
    assert extract_payment_mode("Your VPA abc@okaxis is debited for Rs.100") == "UPI"


def test_extract_transaction_fields():
    result = extract_transaction_fields("Rs.95.15 on Zomato charged via Simpl.", "JK-SmplPL")
    assert result["amount"] == 95.15
    assert result["direction"] == "debit"
    assert result["payment_mode"] == "BNPL"
    assert result["merchant"] == "Zomato"
