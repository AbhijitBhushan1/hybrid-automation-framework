import pytest

from api_framework.auth.api_key_auth import ApiKeyAuth


def test_api_key_auth():

    auth = ApiKeyAuth("secret123")

    headers = auth.authenticate()

    assert headers == {
        "X-API-Key": "secret123"
    }


def test_api_key_custom_header():

    auth = ApiKeyAuth(
        "secret123",
        header_name="X-Client-Key"
    )

    assert auth.authenticate() == {
        "X-Client-Key": "secret123"
    }


def test_api_key_empty():

    with pytest.raises(ValueError):
        ApiKeyAuth("")