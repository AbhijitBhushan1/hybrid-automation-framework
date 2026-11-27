from threading import Lock

from api_framework.auth.login_handler import LoginHandler
from api_framework.auth.token_manager import TokenManager


class AuthService:

    def __init__(
        self,
        login_handler: LoginHandler,
        username: str,
        password: str,
        refresh_buffer_seconds: int = 60
    ):
        self.login_handler = login_handler
        self.username = username
        self.password = password
        self.refresh_buffer_seconds = refresh_buffer_seconds

        self.token_manager: TokenManager | None = None
        self._lock = Lock()

    def get_access_token(self) -> str:

        with self._lock:

            if self.token_manager is None:
                self.token_manager = self.login_handler.login(
                    self.username,
                    self.password
                )

            elif self.token_manager.needs_refresh(
                self.refresh_buffer_seconds
            ):
                if self.token_manager.refresh_token:
                    self.token_manager = self.login_handler.refresh(
                        self.token_manager
                    )
                else:
                    self.token_manager = self.login_handler.login(
                        self.username,
                        self.password
                    )

            return self.token_manager.access_token
    
    
    def refresh_after_unauthorized(
        self,
        failed_access_token: str
    ) -> str:

        with self._lock:

            if self.token_manager is None:
                self.token_manager = self.login_handler.login(
                    self.username,
                    self.password
                )

            # Another request may already have refreshed the token.
            elif self.token_manager.access_token != failed_access_token:
                return self.token_manager.access_token

            elif self.token_manager.refresh_token:
                self.token_manager = self.login_handler.refresh(
                    self.token_manager
                )

            else:
                self.token_manager = self.login_handler.login(
                    self.username,
                    self.password
                )

            return self.token_manager.access_token
    