from api_framework.auth.login_handler import LoginHandler
from api_framework.core.api_client import ApiClient


def test_login_returns_token_manager():

    client = ApiClient(
        base_url="https://dummyjson.com"
    )

    try:
        login_handler = LoginHandler(client)

        token_manager = login_handler.login(
            username="emilys",
            password="emilyspass"
        )

        assert token_manager.access_token
        assert token_manager.refresh_token
        assert not token_manager.is_token_expired()

    finally:
        client.close()

def test_refresh_updates_tokens():

    client = ApiClient(
        base_url="https://dummyjson.com"
    )

    try:
        login_handler = LoginHandler(client)

        # Step 1: Login
        token_manager = login_handler.login(
            username="emilys",
            password="emilyspass"
        )

        # Step 2: Capture expiry BEFORE refresh
        old_expiry = token_manager.expire_at

        # Step 3: Refresh
        updated_token_manager = login_handler.refresh(
            token_manager
        )

        # Step 4: Verify refreshed token state
        assert updated_token_manager.access_token
        assert updated_token_manager.refresh_token

        # Verify expiry was extended
        assert updated_token_manager.expire_at > old_expiry

    finally:
        client.close()