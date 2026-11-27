
from api_framework.auth.base_auth import BaseAuth
from api_framework.auth.auth_service import AuthService


class BearerAuth(BaseAuth):

    def __init__(
        self,
        token: str | AuthService | None = None,
        auth_service: AuthService | None = None
    ):

        # Support BearerAuth(auth_service) positional usage
        if token is not None and not isinstance(token, str):
            if auth_service is not None:
                raise ValueError(
                    "Provide either token or AuthService, not both"
                )

            auth_service = token
            token = None

        if token is not None and auth_service is not None:
            raise ValueError(
                "Provide either token or AuthService, not both"
            )

        if token is None and auth_service is None:
            raise ValueError(
                "Either token or AuthService must be provided"
            )

        # Validate only static tokens here.
        if token is not None and not token.strip():
            raise ValueError("Bearer token cannot be empty")

        self.token = token
        self.auth_service = auth_service

    def authenticate(self) -> dict[str, str]:

        if self.auth_service is not None:
            access_token = self.auth_service.get_access_token()
        else:
            access_token = self.token

        if not access_token or not isinstance(access_token, str) or not access_token.strip():
            raise ValueError("Bearer token cannot be empty")

        return {
            "Authorization": f"Bearer {access_token}"
        }

    def refresh_after_unauthorized(
        self,
        failed_access_token: str
    ) -> str:

        if self.auth_service is None:
            raise RuntimeError(
                "Token refresh is not supported for static Bearer tokens"
            )

        return self.auth_service.refresh_after_unauthorized(
            failed_access_token
        )
