from api_framework.auth.base_auth import BaseAuth
from api_framework.auth.bearer_auth import BearerAuth


class AuthProvider:

    _registry = {}

    @classmethod
    def register(
        cls,
        auth_type: str,
        auth_class: type[BaseAuth]
    ):

        if not auth_type or not auth_type.strip():
            raise ValueError("Authentication type cannot be empty")

        if not isinstance(auth_class, type) or not issubclass(auth_class, BaseAuth):
            raise TypeError(
                "Authentication class must inherit from BaseAuth"
            )

        cls._registry[auth_type.strip().lower()] = auth_class

    @classmethod
    def create(cls, auth_config: dict) -> BaseAuth:

        if not isinstance(auth_config, dict):
            raise TypeError(
                "Authentication configuration must be a dictionary"
            )

        auth_type = auth_config.get("type")

        if not isinstance(auth_type, str) or not auth_type.strip():
            raise ValueError("Authentication type is required")

        auth_type = auth_type.strip().lower()

        auth_class = cls._registry.get(auth_type)

        if auth_class is None:
            raise ValueError(
                f"Unsupported authentication type: {auth_type}"
            )

        auth_params = {
            key: value
            for key, value in auth_config.items()
            if key != "type"
        }

        return auth_class(**auth_params)


AuthProvider.register("bearer", BearerAuth)