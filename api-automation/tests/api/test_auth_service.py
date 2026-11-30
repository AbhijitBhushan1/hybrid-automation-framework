from unittest.mock import Mock
import pytest
from concurrent.futures import ThreadPoolExecutor

from api_framework.auth.auth_service import AuthService
from datetime import datetime, timedelta, timezone
from api_framework.auth.token_manager import TokenManager


@pytest.mark.regression
def test_auth_service_propagates_refresh_failure():

    login_handler = Mock()

    token_manager = TokenManager(
        access_token="old-access-token",
        refresh_token="old-refresh-token",
        expire_in=3600
    )

    login_handler.login.return_value = token_manager

    login_handler.refresh.side_effect = RuntimeError(
        "Token refresh failed"
    )

    auth_service = AuthService(
        login_handler=login_handler,
        username="test_user",
        password="test_password"
    )

    # Initial login
    auth_service.get_access_token()

    # Simulate token nearing expiry
    auth_service.token_manager.expire_at = (
        datetime.now(timezone.utc) + timedelta(seconds=30)
    )

    # Refresh failure should propagate
    with pytest.raises(RuntimeError, match="Token refresh failed"):
        auth_service.get_access_token()

    login_handler.login.assert_called_once()
    login_handler.refresh.assert_called_once()
    

@pytest.mark.smoke
def test_concurrent_401_requests_refresh_token_only_once():

    login_handler = Mock()

    old_token_manager = TokenManager(
        access_token="old-access-token",
        refresh_token="old-refresh-token",
        expire_in=3600
    )

    login_handler.login.return_value = old_token_manager

    def refresh_token(token_manager):

        # Simulate a small delay during token refresh
        import time
        time.sleep(0.2)

        token_manager.update_token(
            access_token="new-access-token",
            refresh_token="new-refresh-token",
            expire_in=3600
        )

        return token_manager

    login_handler.refresh.side_effect = refresh_token

    auth_service = AuthService(
        login_handler=login_handler,
        username="test_user",
        password="test_password"
    )

    # Initial login
    auth_service.get_access_token()

    failed_access_token = auth_service.token_manager.access_token

    # Simulate five parallel requests receiving 401
    with ThreadPoolExecutor(max_workers=5) as executor:

        futures = [
            executor.submit(
                auth_service.refresh_after_unauthorized,
                failed_access_token
            )
            for _ in range(5)
        ]

        results = [
            future.result()
            for future in futures
        ]

    # All requests should receive the new token
    assert results == ["new-access-token"] * 5

    # Only one refresh operation should happen
    login_handler.refresh.assert_called_once()

    # Login should happen only once
    login_handler.login.assert_called_once()
