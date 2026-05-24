from app.categorizer import categorize_sms


def test_otp_is_non_transaction():
    result = categorize_sms("JM-ZOMATO", "704982 is your Zomato verification code. Enjoy :-)")
    assert result["is_transaction"] is False
    assert result["message_type"] == "otp"
    assert result["source"] == "rule_filter"


def test_zomato_is_food():
    result = categorize_sms("JK-SmplPL", "Rs.95.15 on Zomato charged via Simpl.")
    assert result["is_transaction"] is True
    assert result["category"] == "Food & Drinks"
    assert result["source"] == "rule"


def test_indian_bank_debit_is_transaction():
    result = categorize_sms(
        "VM-IndBnk",
        "Your VPA sanju39chd@okaxis linked to Indian Bank a/c no. XXXXXX4658 is debited for Rs.299.00 and credited to euronetgpay.pay@icici (UPI Ref no 212355781017).-Indian Bank"
    )
    assert result["is_transaction"] is True
    assert result["amount"] == 299.00
    assert result["direction"] == "debit"
