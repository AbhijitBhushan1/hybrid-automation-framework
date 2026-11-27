import pytest

from api_framework.auth.basic_auth import BasicAuth


def test_basic_auth():

    auth = BasicAuth("admin", "password123")

    headers = auth.authenticate()

    assert headers["Authorization"].startswith("Basic ")

    assert headers["Authorization"] == (
        "Basic YWRtaW46cGFzc3dvcmQxMjM="
    )


def test_basic_auth_empty_credentials():

    with pytest.raises(ValueError):
        BasicAuth("", "password123")