
from datetime import datetime, timedelta, timezone


class TokenManager:

    def __init__(
        self,
        access_token: str,
        refresh_token: str | None,
        expire_in: int
    ):
        self.access_token = access_token
        self.refresh_token = refresh_token

        self.expire_at = (
            datetime.now(timezone.utc)
            + timedelta(seconds=expire_in)
        )

    def is_token_expired(self) -> bool:
        return datetime.now(timezone.utc) >= self.expire_at

    def needs_refresh(self, buffer_seconds: int = 60) -> bool:
        refresh_time = (
            self.expire_at - timedelta(seconds=buffer_seconds)
        )

        return datetime.now(timezone.utc) >= refresh_time

    def update_token(
        self,
        access_token: str,
        refresh_token: str | None,
        expire_in: int
    ) -> None:

        self.access_token = access_token

        if refresh_token:
            self.refresh_token = refresh_token

        # Update expiry using the same attribute used by expiry checks.
        self.expire_at = (
            datetime.now(timezone.utc)
            + timedelta(seconds=expire_in)
        )
