import pytest
import httpx
from api_framework.core.api_client import ApiClient
from api_framework.auth.login_handler import LoginHandler
from api_framework.auth.auth_service import AuthService
from api_framework.auth.bearer_auth import BearerAuth
from api_framework.mock.mock_service import MockService
from concurrent.futures import ThreadPoolExecutor
from threading import Barrier, Lock
from datetime import datetime, timedelta, timezone


def test_api_client_refreshes_token_after_401():

    auth_client = ApiClient(
        base_url="https://dummyjson.com"
    )

    login_handler = LoginHandler(auth_client)

    auth_service = AuthService(
        login_handler=login_handler,
        username="testuser",
        password="testpassword"
    )

    api_client = ApiClient(
        base_url="https://dummyjson.com",
        auth=BearerAuth(auth_service=auth_service)
    )

    try:
        # Initial login response
        login_response = MockService.create_response(
            method="POST",
            url="https://dummyjson.com/auth/login",
            status_code=200,
            json_data={
                "accessToken": "old_token",
                "refreshToken": "refresh_token_1",
                "expiresIn": 3600
            }
        )

        # Token refresh response
        refresh_response = MockService.create_response(
            method="POST",
            url="https://dummyjson.com/auth/refresh",
            status_code=200,
            json_data={
                "accessToken": "new_token",
                "refreshToken": "refresh_token_2"
            }
        )

        # Protected API responses
        unauthorized_response = MockService.create_response(
            method="GET",
            url="https://dummyjson.com/users",
            status_code=401,
            json_data={"message": "Unauthorized"}
        )

        success_response = MockService.create_response(
            method="GET",
            url="https://dummyjson.com/users",
            status_code=200,
            json_data={
                "users": [{"id": 1, "firstName": "John"}]
            }
        )

        # Mock login and refresh
        auth_mock = MockService.mock_method(
            target=auth_client.client,
            method_name="request"
        )

        MockService.set_responses(
            auth_mock,
            [login_response, refresh_response]
        )

        # Mock protected API
        api_mock = MockService.mock_method(
            target=api_client.client,
            method_name="request"
        )

        MockService.set_responses(
            api_mock,
            [unauthorized_response, success_response]
        )

        # Execute request
        response = api_client.get("/users")

        # Verify response
        assert response.status_code == 200
        assert response.json()["users"][0]["id"] == 1

        # Verify request counts
        assert api_mock.call_count == 2
        assert auth_mock.call_count == 2

        # Verify old and refreshed tokens
        first_headers = api_mock.call_args_list[0].kwargs["headers"]
        second_headers = api_mock.call_args_list[1].kwargs["headers"]

        assert first_headers["Authorization"] == "Bearer old_token"
        assert second_headers["Authorization"] == "Bearer new_token"

    finally:
        api_client.close()
        auth_client.close()
        
        

def test_api_client_propagates_refresh_failure():

    auth_client = ApiClient(
        base_url="https://dummyjson.com"
    )

    login_handler = LoginHandler(auth_client)

    auth_service = AuthService(
        login_handler=login_handler,
        username="testuser",
        password="testpassword"
    )

    api_client = ApiClient(
        base_url="https://dummyjson.com",
        auth=BearerAuth(auth_service=auth_service)
    )

    try:
        login_response = MockService.create_response(
            method="POST",
            url="https://dummyjson.com/auth/login",
            status_code=200,
            json_data={
                "accessToken": "old_token",
                "refreshToken": "refresh_token_1",
                "expiresIn": 3600
            }
        )

        refresh_failure = MockService.create_response(
            method="POST",
            url="https://dummyjson.com/auth/refresh",
            status_code=500,
            json_data={"message": "Internal Server Error"}
        )

        unauthorized_response = MockService.create_response(
            method="GET",
            url="https://dummyjson.com/users",
            status_code=401,
            json_data={"message": "Unauthorized"}
        )

        auth_mock = MockService.mock_method(
            target=auth_client.client,
            method_name="request"
        )

        MockService.set_responses(
            auth_mock,
            [login_response, refresh_failure]
        )

        api_mock = MockService.mock_method(
            target=api_client.client,
            method_name="request",
            return_value=unauthorized_response
        )

        with pytest.raises(Exception):
            api_client.get("/users")

        assert api_mock.call_count == 1
        assert auth_mock.call_count == 2

    finally:
        api_client.close()
        auth_client.close()
        

def test_concurrent_requests_refresh_token_only_once():

    auth_client = ApiClient(
        base_url="https://dummyjson.com"
    )

    login_handler = LoginHandler(auth_client)

    auth_service = AuthService(
        login_handler=login_handler,
        username="testuser",
        password="testpassword"
    )

    api_client = ApiClient(
        base_url="https://dummyjson.com",
        auth=BearerAuth(auth_service=auth_service)
    )

    try:
        login_response = MockService.create_response(
            method="POST",
            url="https://dummyjson.com/auth/login",
            status_code=200,
            json_data={
                "accessToken": "old_token",
                "refreshToken": "refresh_token_1",
                "expiresIn": 3600
            }
        )

        refresh_response = MockService.create_response(
            method="POST",
            url="https://dummyjson.com/auth/refresh",
            status_code=200,
            json_data={
                "accessToken": "new_token",
                "refreshToken": "refresh_token_2"
            }
        )

        auth_mock = MockService.mock_method(
            target=auth_client.client,
            method_name="request"
        )

        MockService.set_responses(
            auth_mock,
            [login_response, refresh_response]
        )

        barrier = Barrier(2)
        counter_lock = Lock()
        request_count = 0

        def response_factory(method, url, **kwargs):
            nonlocal request_count

            with counter_lock:
                request_count += 1
                current_call = request_count

            if current_call <= 2:
                barrier.wait(timeout=10)

                return MockService.create_response(
                    method="GET",
                    url="https://dummyjson.com/users",
                    status_code=401,
                    json_data={"message": "Unauthorized"}
                )

            return MockService.create_response(
                method="GET",
                url="https://dummyjson.com/users",
                status_code=200,
                json_data={"users": [{"id": 1}]}
            )

        api_mock = MockService.mock_dynamic_response(
            target=api_client.client,
            method_name="request",
            response_factory=response_factory
        )

        with ThreadPoolExecutor(max_workers=2) as executor:
            futures = [
                executor.submit(api_client.get, "/users"),
                executor.submit(api_client.get, "/users")
            ]

            responses = [
                future.result(timeout=20)
                for future in futures
            ]

        assert all(
            response.status_code == 200
            for response in responses
        )

        assert api_mock.call_count == 4
        assert auth_mock.call_count == 2

        assert (
            auth_service.token_manager.access_token
            == "new_token"
        )

    finally:
        api_client.close()
        auth_client.close()


def test_auth_service_refreshes_expired_token():

    auth_client = ApiClient(
        base_url="https://dummyjson.com"
    )

    login_handler = LoginHandler(auth_client)

    auth_service = AuthService(
        login_handler=login_handler,
        username="testuser",
        password="testpassword"
    )

    try:
        login_response = MockService.create_response(
            method="POST",
            url="https://dummyjson.com/auth/login",
            status_code=200,
            json_data={
                "accessToken": "old_token",
                "refreshToken": "refresh_token_1",
                "expiresIn": 3600
            }
        )

        refresh_response = MockService.create_response(
            method="POST",
            url="https://dummyjson.com/auth/refresh",
            status_code=200,
            json_data={
                "accessToken": "new_token",
                "refreshToken": "refresh_token_2"
            }
        )

        auth_mock = MockService.mock_method(
            target=auth_client.client,
            method_name="request"
        )

        MockService.set_responses(
            auth_mock,
            [login_response, refresh_response]
        )

        # First call performs login
        first_token = auth_service.get_access_token()

        assert first_token == "old_token"
        assert auth_mock.call_count == 1

        # Force token expiry
        auth_service.token_manager.expire_at = (
            datetime.now(timezone.utc) - timedelta(seconds=1)
        )

        # Second call should refresh automatically
        second_token = auth_service.get_access_token()

        assert second_token == "new_token"
        assert auth_mock.call_count == 2

        assert (
            auth_service.token_manager.refresh_token
            == "refresh_token_2"
        )

    finally:
        auth_client.close()


def test_static_bearer_token_does_not_refresh():

    api_client = ApiClient(
        base_url="https://dummyjson.com",
        auth=BearerAuth(token="static_token")
    )

    try:
        mock_response = MockService.create_response(
            method="GET",
            url="https://dummyjson.com/users",
            status_code=200,
            json_data={"users": [{"id": 1}]}
        )

        api_mock = MockService.mock_method(
            target=api_client.client,
            method_name="request",
            return_value=mock_response
        )

        response = api_client.get("/users")

        assert response.status_code == 200
        assert api_mock.call_count == 1

        headers = api_mock.call_args.kwargs["headers"]

        assert headers["Authorization"] == "Bearer static_token"

        assert api_client.auth.auth_service is None

    finally:
        api_client.close()


def test_auth_service_relogin_when_refresh_token_missing():

    auth_client = ApiClient(
        base_url="https://dummyjson.com"
    )

    login_handler = LoginHandler(auth_client)

    auth_service = AuthService(
        login_handler=login_handler,
        username="testuser",
        password="testpassword"
    )

    try:
        first_login = MockService.create_response(
            method="POST",
            url="https://dummyjson.com/auth/login",
            status_code=200,
            json_data={
                "accessToken": "old_token",
                "expiresIn": 3600
            }
        )

        second_login = MockService.create_response(
            method="POST",
            url="https://dummyjson.com/auth/login",
            status_code=200,
            json_data={
                "accessToken": "new_token",
                "expiresIn": 3600
            }
        )

        auth_mock = MockService.mock_method(
            target=auth_client.client,
            method_name="request"
        )

        MockService.set_responses(
            auth_mock,
            [first_login, second_login]
        )

        first_token = auth_service.get_access_token()

        assert first_token == "old_token"
        assert auth_service.token_manager.refresh_token is None

        # Force token expiry
        auth_service.token_manager.expire_at = (
            datetime.now(timezone.utc) - timedelta(seconds=1)
        )

        second_token = auth_service.get_access_token()

        assert second_token == "new_token"
        assert auth_mock.call_count == 2

    finally:
        auth_client.close()


def test_api_client_does_not_retry_after_second_401():

    auth_client = ApiClient(
        base_url="https://dummyjson.com"
    )

    login_handler = LoginHandler(auth_client)

    auth_service = AuthService(
        login_handler=login_handler,
        username="testuser",
        password="testpassword"
    )

    api_client = ApiClient(
        base_url="https://dummyjson.com",
        auth=BearerAuth(auth_service=auth_service)
    )

    try:
        login_response = MockService.create_response(
            method="POST",
            url="https://dummyjson.com/auth/login",
            status_code=200,
            json_data={
                "accessToken": "old_token",
                "refreshToken": "refresh_token_1",
                "expiresIn": 3600
            }
        )

        refresh_response = MockService.create_response(
            method="POST",
            url="https://dummyjson.com/auth/refresh",
            status_code=200,
            json_data={
                "accessToken": "new_token",
                "refreshToken": "refresh_token_2"
            }
        )

        first_unauthorized = MockService.create_response(
            method="GET",
            url="https://dummyjson.com/users",
            status_code=401,
            json_data={"message": "Old token rejected"}
        )

        second_unauthorized = MockService.create_response(
            method="GET",
            url="https://dummyjson.com/users",
            status_code=401,
            json_data={"message": "New token also rejected"}
        )

        auth_mock = MockService.mock_method(
            target=auth_client.client,
            method_name="request"
        )

        MockService.set_responses(
            auth_mock,
            [login_response, refresh_response]
        )

        api_mock = MockService.mock_method(
            target=api_client.client,
            method_name="request"
        )

        MockService.set_responses(
            api_mock,
            [first_unauthorized, second_unauthorized]
        )

        response = api_client.get("/users")

        # Final response should remain 401
        assert response.status_code == 401
        assert response.json()["message"] == (
            "New token also rejected"
        )

        # Exactly one retry
        assert api_mock.call_count == 2

        # One login + one refresh
        assert auth_mock.call_count == 2

        first_headers = (
            api_mock.call_args_list[0].kwargs["headers"]
        )

        second_headers = (
            api_mock.call_args_list[1].kwargs["headers"]
        )

        assert (
            first_headers["Authorization"]
            == "Bearer old_token"
        )

        assert (
            second_headers["Authorization"]
            == "Bearer new_token"
        )

    finally:
        api_client.close()
        auth_client.close()



def test_refresh_token_rotation():

    auth_client = ApiClient(
        base_url="https://dummyjson.com"
    )

    login_handler = LoginHandler(auth_client)

    auth_service = AuthService(
        login_handler=login_handler,
        username="testuser",
        password="testpassword"
    )

    try:
        login_response = MockService.create_response(
            method="POST",
            url="https://dummyjson.com/auth/login",
            status_code=200,
            json_data={
                "accessToken": "old_token",
                "refreshToken": "refresh_token_1",
                "expiresIn": 3600
            }
        )

        first_refresh_response = MockService.create_response(
            method="POST",
            url="https://dummyjson.com/auth/refresh",
            status_code=200,
            json_data={
                "accessToken": "new_token",
                "refreshToken": "refresh_token_2"
            }
        )

        second_refresh_response = MockService.create_response(
            method="POST",
            url="https://dummyjson.com/auth/refresh",
            status_code=200,
            json_data={
                "accessToken": "latest_token",
                "refreshToken": "refresh_token_3"
            }
        )

        auth_mock = MockService.mock_method(
            target=auth_client.client,
            method_name="request"
        )

        MockService.set_responses(
            auth_mock,
            [
                login_response,
                first_refresh_response,
                second_refresh_response
            ]
        )

        # Initial login
        assert auth_service.get_access_token() == "old_token"

        assert (
            auth_service.token_manager.refresh_token
            == "refresh_token_1"
        )

        # First refresh
        assert auth_service.refresh_after_unauthorized(
            "old_token"
        ) == "new_token"

        assert (
            auth_service.token_manager.refresh_token
            == "refresh_token_2"
        )

        # Second refresh must use rotated refresh token
        assert auth_service.refresh_after_unauthorized(
            "new_token"
        ) == "latest_token"

        assert (
            auth_service.token_manager.refresh_token
            == "refresh_token_3"
        )

        assert auth_mock.call_count == 3

        first_refresh_payload = (
            auth_mock.call_args_list[1].kwargs["json"]
        )

        second_refresh_payload = (
            auth_mock.call_args_list[2].kwargs["json"]
        )

        assert (
            first_refresh_payload["refreshToken"]
            == "refresh_token_1"
        )

        assert (
            second_refresh_payload["refreshToken"]
            == "refresh_token_2"
        )

    finally:
        auth_client.close()
        
        

def test_login_failure_prevents_protected_api_request():

    auth_client = ApiClient(
        base_url="https://dummyjson.com"
    )

    protected_client = None

    try:
        login_handler = LoginHandler(auth_client)

        auth_service = AuthService(
            login_handler=login_handler,
            username="invalid_user",
            password="wrong_password"
        )

        bearer_auth = BearerAuth(
            auth_service=auth_service
        )

        protected_client = ApiClient(
            base_url="https://dummyjson.com",
            auth=bearer_auth
        )

        # Mock login API to return 401
        login_response = MockService.create_response(
            method="POST",
            url="https://dummyjson.com/auth/login",
            status_code=401,
            json_data={
                "message": "Invalid credentials"
            }
        )

        login_mock = MockService.mock_method(
            target=auth_client.client,
            method_name="request",
            return_value=login_response
        )

        # Monitor protected API request
        protected_mock = MockService.mock_method(
            target=protected_client.client,
            method_name="request"
        )

        # Login failure should propagate as HTTPStatusError
        with pytest.raises(httpx.HTTPStatusError):
            protected_client.get("/users")

        # Login was attempted exactly once
        assert login_mock.call_count == 1

        # Protected API must never be called
        assert protected_mock.call_count == 0

        # No token should have been stored
        assert auth_service.token_manager is None

    finally:
        auth_client.close()

        if protected_client is not None:
            protected_client.close()




