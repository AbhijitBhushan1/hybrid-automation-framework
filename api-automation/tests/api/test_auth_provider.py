import pytest

from api_framework.auth.auth_provider import AuthProvider
from api_framework.auth.bearer_auth import BearerAuth
from api_framework.auth.base_auth import BaseAuth



def test_auth_provider_creates_bearer_auth():

    auth = AuthProvider.create({
        "type": "bearer",
        "token": "test-token-123"
    })

    assert isinstance(auth, BearerAuth)

    assert auth.authenticate() == {
        "Authorization": "Bearer test-token-123"
    }


def test_auth_provider_case_insensitive():

    auth = AuthProvider.create({
        "type": "BEARER",
        "token": "test-token-123"
    })

    assert isinstance(auth, BearerAuth)

@pytest.mark.parametrize(
    "auth_type",
    ["oauth", "basic", "api_key"]
)
def test_unsupported_auth_type(auth_type):

    with pytest.raises(
        ValueError,
        match="Unsupported authentication type"
    ):
        AuthProvider.create({
            "type": auth_type
        })


def test_missing_auth_type():

    with pytest.raises(
        ValueError,
        match="Authentication type is required"
    ):
        AuthProvider.create({
            "token": "test-token"
        })


@pytest.mark.parametrize(
    "invalid_config",
    [
        None,
        "bearer",
        [],
        123
    ]
)
def test_invalid_auth_configuration(invalid_config):

    with pytest.raises(
        TypeError,
        match="Authentication configuration must be a dictionary"
    ):
        AuthProvider.create(invalid_config)


def test_missing_bearer_token():

    with pytest.raises((TypeError, ValueError)):
        AuthProvider.create({
            "type": "bearer"
        })


def test_empty_bearer_token():

    with pytest.raises(
        ValueError,
        match="Bearer token cannot be empty"
    ):
        AuthProvider.create({
            "type": "bearer",
            "token": ""
        })

class DummyAuth(BaseAuth):

    def __init__(self, api_key: str):
        self.api_key = api_key

    def authenticate(self) -> dict[str, str]:
        return {
            "X-Dummy-Key": self.api_key
        }


def test_auth_provider_supports_new_strategy(monkeypatch):

    monkeypatch.setattr(
        AuthProvider,
        "_registry",
        AuthProvider._registry.copy()
    )

    AuthProvider.register("dummy", DummyAuth)

    auth = AuthProvider.create({
        "type": "dummy",
        "api_key": "dummy123"
    })

    assert isinstance(auth, DummyAuth)

    assert auth.authenticate() == {
        "X-Dummy-Key": "dummy123"
    }