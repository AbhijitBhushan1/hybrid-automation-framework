import pytest
from unittest.mock import Mock

from api_framework.auth.bearer_auth import BearerAuth


def test_bearer_auth_returns_authorization_header():

    auth_service = Mock()

    auth_service.get_access_token.return_value = "test-token-123"

    auth = BearerAuth(auth_service)

    headers = auth.authenticate()

    assert headers == {
        "Authorization": "Bearer test-token-123"
    }

    auth_service.get_access_token.assert_called_once()


@pytest.mark.parametrize(
    "token",
    ["", " ", None]
)
def test_bearer_auth_rejects_invalid_token(token):

    auth_service = Mock()

    auth_service.get_access_token.return_value = token

    auth = BearerAuth(auth_service)

    with pytest.raises(ValueError):
        auth.authenticate()