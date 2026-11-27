from api_framework.core.api_client import ApiClient
from api_framework.auth.token_manager import TokenManager


class LoginHandler:

    def __init__(self, api_client: ApiClient):
        self.api_client = api_client

    def login(self, username: str, password: str) -> TokenManager:

        payload = {
            "username": username,
            "password": password
        }

        response = self.api_client.post(
            endpoint="/auth/login",
            payload=payload
        )

        response.raise_for_status()

        login_data = response.json()

        access_token = login_data["accessToken"]
        refresh_token = login_data.get("refreshToken")
        expire_in = login_data.get("expiresIn", 3600)

        return TokenManager(
            access_token=access_token,
            refresh_token=refresh_token,
            expire_in=expire_in
       )

    def refresh(self, token_manager: TokenManager) -> TokenManager:
        payload = {
        "refreshToken": token_manager.refresh_token,
        "expiresInMins": 60
    }
        response = self.api_client.post(
        endpoint="/auth/refresh",
        payload=payload
    )
        response.raise_for_status()
        refresh_data = response.json()
        access_token = refresh_data["accessToken"]
        refresh_token = refresh_data["refreshToken"]
        token_manager.update_token(
        access_token=access_token,
        refresh_token=refresh_token,
        expire_in=3600
    )
        return token_manager   