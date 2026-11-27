from api_framework.auth.token_manager import TokenManager

from datetime import datetime, timedelta, timezone


def test_update_token_resets_expiry():


    token_manager = TokenManager(
        access_token="old_access",
        refresh_token="old_refresh",
        expire_in=30
    )

    old_expiry = token_manager.expire_at

    token_manager.update_token(
        access_token="new_access",
        refresh_token="new_refresh",
        expire_in=3600
    )

    assert token_manager.access_token == "new_access"
    assert token_manager.refresh_token == "new_refresh"
    assert token_manager.expire_at > old_expiry

    assert token_manager.is_token_expired() is False
