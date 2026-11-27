
from unittest.mock import Mock

import httpx
from datetime import datetime, timedelta, timezone
from email.utils import format_datetime



def test_get_users_api_with_mock_response(api_client):

    # Step 1: Prepare mock response data
    mock_response_data = {
        "users": [
            {
                "id": 1,
                "firstName": "John",
                "lastName": "Doe",
                "email": "john@example.com"
            }
        ],
        "total": 1,
        "skip": 0,
        "limit": 30
    }

    # Step 2: Create mock HTTP response
    mock_response = Mock(spec=httpx.Response)

    mock_response.status_code = 200
    mock_response.json.return_value = mock_response_data

    # Step 3: Replace HTTPX request method with mock
    mock_request = Mock(return_value=mock_response)

    api_client.client.request = mock_request

    # Step 4: Execute actual ApiClient GET method
    response = api_client.get("/users")

    # Step 5: Validate HTTP response
    assert response.status_code == 200

    response_data = response.json()

    assert response_data["total"] == 1
    assert len(response_data["users"]) == 1

    first_user = response_data["users"][0]

    assert first_user["firstName"] == "John"
    assert first_user["email"] == "john@example.com"

    # Step 6: Verify HTTP request
    mock_request.assert_called_once_with(
        "GET",
        "/users",
        headers={},
        params=None
    )


def test_get_users_api_with_mock_server_error(api_client):

    # Step 1: Prepare mock error response
    mock_response = Mock(spec=httpx.Response)

    mock_response.status_code = 500
    mock_response.json.return_value = {
        "error": "Internal Server Error"
    }

    # Step 2: Replace HTTPX request method
    mock_request = Mock(return_value=mock_response)

    api_client.client.request = mock_request

    # Step 3: Execute actual API client method
    response = api_client.get("/users")

    # Step 4: Validate server error response
    assert response.status_code == 500

    response_data = response.json()

    assert response_data["error"] == "Internal Server Error"

    # Step 5: Verify request
    mock_request.assert_called_once()


def test_payment_success_returns_home_page_redirect(api_client):

    # Step 1: Prepare mock payment response
    mock_response = Mock(spec=httpx.Response)

    mock_response.status_code = 303
    mock_response.headers = {
        "Location": "https://app.example.com/home"
    }

    # Step 2: Replace HTTPX request method
    mock_request = Mock(return_value=mock_response)

    api_client.client.request = mock_request

    # Step 3: Simulate payment confirmation request
    response = api_client.post(
        "/payment/confirm",
        payload={"payment_id": "PAY-123"}
    )

    # Step 4: Validate payment response
    assert response.status_code == 303

    # Step 5: Validate redirect URL
    redirect_url = response.headers["Location"]

    assert redirect_url == "https://app.example.com/home"

    # Step 6: Verify request
    mock_request.assert_called_once()

def test_api_client_retries_on_429(api_client):

    url = "https://dummyjson.com/users"

    response_429_1 = httpx.Response(
        status_code=429,
        headers={"Retry-After": "0"},
        request=httpx.Request("GET", url)
    )

    response_429_2 = httpx.Response(
        status_code=429,
        headers={"Retry-After": "0"},
        request=httpx.Request("GET", url)
    )

    response_200 = httpx.Response(
        status_code=200,
        json={"users": []},
        request=httpx.Request("GET", url)
    )

    api_client.client.request = Mock(
        side_effect=[
            response_429_1,
            response_429_2,
            response_200
        ]
    )

    response = api_client.get("/users")

    assert response.status_code == 200
    assert api_client.client.request.call_count == 3  
    

def test_api_client_stops_after_max_429_retries(api_client):

    url = "https://dummyjson.com/users"

    response_429 = httpx.Response(
        status_code=429,
        headers={"Retry-After": "0"},
        request=httpx.Request("GET", url)
    )

    api_client.client.request = Mock(
        return_value=response_429
    )

    response = api_client.get("/users")

    assert response.status_code == 429

    # 1 initial request + 3 retries = 4 calls
    assert api_client.client.request.call_count == 4  

def test_api_client_does_not_retry_post_on_429(api_client):

    url = "https://dummyjson.com/users/add"

    response_429 = httpx.Response(
        status_code=429,
        headers={"Retry-After": "0"},
        request=httpx.Request("POST", url)
    )

    api_client.client.request = Mock(
        return_value=response_429
    )

    response = api_client.post(
        "/users/add",
        payload={"firstName": "Test"}
    )

    assert response.status_code == 429
    assert api_client.client.request.call_count == 1

def test_api_client_respects_retry_after_header(api_client):

    url = "https://dummyjson.com/users"

    response_429 = httpx.Response(
        status_code=429,
        headers={"Retry-After": "2"},
        request=httpx.Request("GET", url)
    )

    response_200 = httpx.Response(
        status_code=200,
        json={"users": []},
        request=httpx.Request("GET", url)
    )

    api_client.client.request = Mock(
        side_effect=[response_429, response_200]
    )

    # Capture the actual delay passed to sleep()
    import api_framework.core.api_client as api_client_module

    original_sleep = api_client_module.time.sleep
    captured_delays = []

    api_client_module.time.sleep = lambda delay: captured_delays.append(delay)

    try:
        response = api_client.get("/users")
    finally:
        api_client_module.time.sleep = original_sleep

    assert response.status_code == 200
    assert api_client.client.request.call_count == 2
    assert captured_delays == [2.0]
    
def test_api_client_respects_retry_after_http_date(api_client):

    url = "https://dummyjson.com/users"

    future_time = datetime.now(timezone.utc) + timedelta(seconds=10)
    retry_after_date = format_datetime(future_time, usegmt=True)

    response_429 = httpx.Response(
        status_code=429,
        headers={"Retry-After": retry_after_date},
        request=httpx.Request("GET", url)
    )

    response_200 = httpx.Response(
        status_code=200,
        json={"users": []},
        request=httpx.Request("GET", url)
    )

    api_client.client.request = Mock(
        side_effect=[response_429, response_200]
    )

    import api_framework.core.api_client as api_client_module

    original_sleep = api_client_module.time.sleep
    captured_delays = []

    api_client_module.time.sleep = lambda delay: captured_delays.append(delay)

    try:
        response = api_client.get("/users")
    finally:
        api_client_module.time.sleep = original_sleep

    assert response.status_code == 200
    assert api_client.client.request.call_count == 2

    assert len(captured_delays) == 1
    assert 0 <= captured_delays[0] <= 10