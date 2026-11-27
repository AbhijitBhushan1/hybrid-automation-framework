
import httpx

from api_framework.core.api_client import ApiClient
from api_framework.auth.bearer_auth import BearerAuth


def test_api_client_sends_bearer_token():

    captured_headers = {}

    def mock_handler(request):

        captured_headers["authorization"] = (
            request.headers.get("Authorization")
        )

        return httpx.Response(
            200,
            json={"message": "success"}
        )

    client = ApiClient(
        base_url="https://example.com",
        auth=BearerAuth(token="test-token-123")
    )

    client.client.close()

    client.client = httpx.Client(
        base_url="https://example.com",
        transport=httpx.MockTransport(mock_handler)
    )

    try:
        response = client.get("/protected")

        assert response.status_code == 200

        assert captured_headers["authorization"] == (
            "Bearer test-token-123"
        )

    finally:
        client.close()
