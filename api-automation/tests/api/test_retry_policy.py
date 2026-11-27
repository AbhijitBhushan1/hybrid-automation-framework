
from unittest.mock import Mock

import httpx


def test_users_api_retries_after_429(api_client):

    # Step 1: Prepare mocked responses

    rate_limited_response_1 = Mock(spec=httpx.Response)
    rate_limited_response_1.status_code = 429
    rate_limited_response_1.headers = {"Retry-After": "0"}

    rate_limited_response_2 = Mock(spec=httpx.Response)
    rate_limited_response_2.status_code = 429
    rate_limited_response_2.headers = {"Retry-After": "0"}

    success_response = Mock(spec=httpx.Response)
    success_response.status_code = 200
    success_response.headers = {}
    success_response.json.return_value = {
        "users": [
            {"id": 1, "firstName": "Test", "lastName": "User"}
        ]
    }

    # Step 2: Mock HTTP responses in sequence

    mock_request = Mock(
        side_effect=[
            rate_limited_response_1,
            rate_limited_response_2,
            success_response
        ]
    )

    api_client.client.request = mock_request

    # Step 3: Execute API request
    # ApiClient internally handles 429 retries.

    response = api_client.get("/users")

    # Step 4: Verify results

    assert response.status_code == 200

    assert mock_request.call_count == 3

    assert response.json()["users"][0]["id"] == 1
