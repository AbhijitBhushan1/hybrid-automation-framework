import httpx
import pytest
from unittest.mock import Mock


BASE_URL = "https://dummyjson.com"


@pytest.mark.parametrize("status_code", [400, 403, 404, 409, 422])
def test_api_client_returns_client_error_responses_without_retry(
    api_client,
    status_code
):
    request = httpx.Request("GET", f"{BASE_URL}/users")
    response = httpx.Response(
        status_code=status_code,
        json={"error": f"HTTP {status_code}"},
        request=request
    )

    mock_request = Mock(return_value=response)
    api_client.client.request = mock_request

    actual_response = api_client.get("/users")

    # HTTP error statuses are returned to the test for assertions.
    assert actual_response.status_code == status_code
    assert actual_response.json()["error"] == f"HTTP {status_code}"
    assert mock_request.call_count == 1


def test_api_client_propagates_timeout_exception(api_client):
    mock_request = Mock(
        side_effect=httpx.ReadTimeout("Simulated read timeout")
    )
    api_client.client.request = mock_request

    with pytest.raises(httpx.ReadTimeout):
        api_client.get("/users")

    assert mock_request.call_count == 1


def test_api_client_propagates_connection_exception(api_client):
    mock_request = Mock(
        side_effect=httpx.ConnectError("Simulated connection failure")
    )
    api_client.client.request = mock_request

    with pytest.raises(httpx.ConnectError):
        api_client.get("/users")

    assert mock_request.call_count == 1


def test_api_client_handles_non_json_response_without_crashing(api_client):
    request = httpx.Request("GET", f"{BASE_URL}/users")
    response = httpx.Response(
        status_code=200,
        content=b"this is not valid JSON",
        headers={"Content-Type": "text/plain"},
        request=request
    )

    mock_request = Mock(return_value=response)
    api_client.client.request = mock_request

    actual_response = api_client.get("/users")

    assert actual_response.status_code == 200
    assert actual_response.text == "this is not valid JSON"
    assert mock_request.call_count == 1
