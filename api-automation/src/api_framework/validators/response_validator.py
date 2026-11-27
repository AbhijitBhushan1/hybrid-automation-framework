
from typing import Any, TypeVar

import httpx
from pydantic import BaseModel


ModelType = TypeVar("ModelType", bound=BaseModel)


class ResponseValidator:

    @staticmethod
    def validate_status(
        response: httpx.Response,
        expected_status: int
    ) -> None:

        assert response.status_code == expected_status, (
            f"Expected status {expected_status}, "
            f"but received {response.status_code}"
        )

    @staticmethod
    def validate_headers(
        response: httpx.Response,
        expected_headers: dict[str, str]
    ) -> None:

        for name, expected_value in expected_headers.items():

            actual_value = response.headers.get(name)

            assert actual_value == expected_value, (
                f"Header '{name}' mismatch. "
                f"Expected '{expected_value}', "
                f"received '{actual_value}'"
            )

    @staticmethod
    def validate_body(
        response: httpx.Response,
        model: type[ModelType] | None = None,
        strict: bool = False
    ) -> Any:

        body = response.json()

        if model is None:
            return body

        return model.model_validate(
            body,
            strict=strict
        )

    @staticmethod
    def validate(
        response: httpx.Response,
        expected_status: int | None = None,
        expected_headers: dict[str, str] | None = None,
        response_model: type[ModelType] | None = None,
        strict: bool = False
    ) -> Any:

        if expected_status is not None:
            ResponseValidator.validate_status(
                response,
                expected_status
            )

        if expected_headers:
            ResponseValidator.validate_headers(
                response,
                expected_headers
            )

        return ResponseValidator.validate_body(
            response,
            model=response_model,
            strict=strict
        )
