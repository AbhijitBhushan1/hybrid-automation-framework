import httpx
import pytest

from unittest.mock import Mock

from api_framework.core.api_client import ApiClient
from api_framework.auth.bearer_auth import BearerAuth
from api_framework.auth.auth_service import AuthService
from api_framework.auth.login_handler import LoginHandler
from api_framework.auth.token_manager import TokenManager


@pytest.fixture
def authenticated_client():

    captured_requests = []

    def mock_handler(request: httpx.Request):

        captured_requests.append(request)

        return httpx.Response(
            200,
            json={"message": "success"}
        )

    transport = httpx.MockTransport(mock_handler)

   

    # Step 2: Create a mock LoginHandler
    from unittest.mock import Mock

    login_handler_mock = Mock(spec=LoginHandler)

    # Step 3: Configure initial login response
    from api_framework.auth.token_manager import TokenManager

    token_manager = TokenManager(
        access_token="test-token-123",
        refresh_token="test-refresh-token",
        expire_in=3600
    )

    login_handler_mock.login.return_value = token_manager

    # Step 4: Create AuthService
    auth_service = AuthService(
        login_handler=login_handler_mock,
        username="test-user",
        password="test-password"
    )

    # Step 5: Connect BearerAuth with AuthService
    auth = BearerAuth(auth_service=auth_service)

    # Step 6: Create ApiClient
    client = ApiClient(
        base_url="https://example.com",
        auth=auth
    )

    client.client.close()

    client.client = httpx.Client(
        base_url="https://example.com",
        transport=transport
    )

    yield client, token_manager, captured_requests

    client.close()


def test_api_client_sends_bearer_token(authenticated_client):

    client, token_manager, captured_requests = authenticated_client

    response = client.get("/protected")

    assert response.status_code == 200

    assert captured_requests[0].headers["Authorization"] == (
        "Bearer test-token-123"
    )


@pytest.mark.parametrize(
    "method",
    ["get", "post", "put", "patch", "delete"]
)
def test_bearer_token_sent_for_all_http_methods(
    authenticated_client,
    method
):

    client, token_manager, captured_requests = authenticated_client

    api_method = getattr(client, method)

    if method in ["post", "put", "patch"]:

        response = api_method(
            "/protected",
            payload={"name": "test"}
        )

    else:

        response = api_method("/protected")

    assert response.status_code == 200

    assert captured_requests[-1].headers["Authorization"] == (
        "Bearer test-token-123"
    )


def test_bearer_auth_uses_updated_access_token(authenticated_client):

    client, token_manager, captured_requests = authenticated_client

    # First request uses original token
    client.get("/protected")

    assert captured_requests[-1].headers["Authorization"] == (
        "Bearer test-token-123"
    )

    # Simulate successful token refresh
    token_manager.update_token(
        access_token="updated-token-456",
        refresh_token="updated-refresh-token",
        expire_in=3600
    )

    # Second request should automatically use updated token
    client.get("/protected")

    assert captured_requests[-1].headers["Authorization"] == (
        "Bearer updated-token-456"
    )

def test_api_client_refreshes_token_and_retries_after_401():

    captured_requests = []

    def mock_handler(request: httpx.Request):

        captured_requests.append(request)

        # First request: expired token
        if len(captured_requests) == 1:
            return httpx.Response(
                401,
                json={"message": "Unauthorized"}
            )

        # Second request: refreshed token
        return httpx.Response(
            200,
            json={"message": "Success"}
        )

    transport = httpx.MockTransport(mock_handler)

    # Mock authentication behaviour
    auth = Mock()

    auth.authenticate.return_value = {
        "Authorization": "Bearer old-token"
    }

    auth.refresh_after_unauthorized.return_value = "new-token"

    client = ApiClient(
        base_url="https://example.com",
        auth=auth
    )

    client.client.close()

    client.client = httpx.Client(
        base_url="https://example.com",
        transport=transport
    )

    try:
        response = client.get("/users")

        assert response.status_code == 200

        # Exactly two requests should be sent
        assert len(captured_requests) == 2

        # First request uses old token
        assert captured_requests[0].headers["Authorization"] == (
            "Bearer old-token"
        )

        # Retry uses new token
        assert captured_requests[1].headers["Authorization"] == (
            "Bearer new-token"
        )

        # Refresh should happen exactly once
        auth.refresh_after_unauthorized.assert_called_once_with(
            "old-token"
        )

    finally:
        client.close()
        

def test_api_client_does_not_retry_more_than_once_after_401():

    captured_requests = []

    def mock_handler(request: httpx.Request):

        captured_requests.append(request)

        # Always return 401, even after token refresh
        return httpx.Response(
            401,
            json={"message": "Unauthorized"}
        )

    transport = httpx.MockTransport(mock_handler)

    auth = Mock()

    auth.authenticate.return_value = {
        "Authorization": "Bearer old-token"
    }

    auth.refresh_after_unauthorized.return_value = "new-token"

    client = ApiClient(
        base_url="https://example.com",
        auth=auth
    )

    client.client.close()

    client.client = httpx.Client(
        base_url="https://example.com",
        transport=transport
    )

    try:
        response = client.get("/users")

        assert response.status_code == 401

        # Initial request + exactly one retry
        assert len(captured_requests) == 2

        assert captured_requests[0].headers["Authorization"] == (
            "Bearer old-token"
        )

        assert captured_requests[1].headers["Authorization"] == (
            "Bearer new-token"
        )

        auth.refresh_after_unauthorized.assert_called_once_with(
            "old-token"
        )

    finally:
        client.close()
        

def test_api_client_does_not_retry_more_than_once_after_401():

    captured_requests = []

    def mock_handler(request: httpx.Request):

        captured_requests.append(request)

        return httpx.Response(
            401,
            json={"message": "Unauthorized"}
        )

    transport = httpx.MockTransport(mock_handler)

    auth = Mock()

    auth.authenticate.return_value = {
        "Authorization": "Bearer old-token"
    }

    auth.refresh_after_unauthorized.return_value = "new-token"

    client = ApiClient(
        base_url="https://example.com",
        auth=auth
    )

    client.client.close()

    client.client = httpx.Client(
        base_url="https://example.com",
        transport=transport
    )

    try:
        response = client.get("/users")

        assert response.status_code == 401

        # Initial request + exactly one retry
        assert len(captured_requests) == 2

        assert captured_requests[0].headers["Authorization"] == (
            "Bearer old-token"
        )

        assert captured_requests[1].headers["Authorization"] == (
            "Bearer new-token"
        )

        auth.refresh_after_unauthorized.assert_called_once_with(
            "old-token"
        )

    finally:
        client.close()


@pytest.mark.parametrize(
    "method_name",
    ["get", "post", "put", "patch", "delete"]
)
def test_all_http_methods_retry_after_401(method_name):

    captured_requests = []

    def mock_handler(request: httpx.Request):

        captured_requests.append(request)

        if len(captured_requests) == 1:
            return httpx.Response(
                401,
                json={"message": "Unauthorized"}
            )

        return httpx.Response(
            200,
            json={"message": "Success"}
        )

    transport = httpx.MockTransport(mock_handler)

    auth = Mock()

    auth.authenticate.return_value = {
        "Authorization": "Bearer old-token"
    }

    auth.refresh_after_unauthorized.return_value = "new-token"

    client = ApiClient(
        base_url="https://example.com",
        auth=auth
    )

    client.client.close()

    client.client = httpx.Client(
        base_url="https://example.com",
        transport=transport
    )

    try:
        request_method = getattr(client, method_name)

        request_args = {}

        if method_name in ["post", "put", "patch"]:
            request_args["payload"] = {"name": "test-user"}

        response = request_method("/users", **request_args)

        assert response.status_code == 200

        assert len(captured_requests) == 2

        assert captured_requests[0].method == method_name.upper()

        assert captured_requests[0].headers["Authorization"] == (
            "Bearer old-token"
        )

        assert captured_requests[1].headers["Authorization"] == (
            "Bearer new-token"
        )

        auth.refresh_after_unauthorized.assert_called_once_with(
            "old-token"
        )

    finally:
        client.close()     
        
        
        
    
