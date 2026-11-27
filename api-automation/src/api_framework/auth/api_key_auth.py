from api_framework.auth.base_auth import BaseAuth


class ApiKeyAuth(BaseAuth):

    def __init__(
        self,
        api_key: str,
        header_name: str = "X-API-Key"
    ):

        if not api_key:
            raise ValueError("API key cannot be empty")

        self.api_key = api_key
        self.header_name = header_name

    def authenticate(self) -> dict[str, str]:

        return {
            self.header_name: self.api_key
        }