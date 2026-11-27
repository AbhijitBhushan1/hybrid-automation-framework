from api_framework.utils.log_masker import mask_sensitive_data

def test_mask_financial_data():

    payload = {
        "bank": {
            "cardExpire": "05/28",
            "cardNumber": "3693233511855044",
            "cardType": "Diners Club International",
            "currency": "GBP",
            "iban": "GB74MH2UZLR9TRPHYNU8F8"
        }
    }

    result = mask_sensitive_data(payload)

    assert result["bank"]["cardNumber"] == "******"
    assert result["bank"]["cardExpire"] == "******"
    assert result["bank"]["iban"] == "******"

    assert result["bank"]["cardType"] == "Diners Club International"
    assert result["bank"]["currency"] == "GBP"