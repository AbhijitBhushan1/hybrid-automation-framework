import httpx
from typing import Any
from unittest.mock import Mock
from collections.abc import Callable
_UNSET = object()


class MockService:

    @staticmethod
    def create_response(
        method: str,
        url: str,
        status_code: int = 200,
        json_data: Any = None,
        response_headers: dict[str, str] | None = None,
        text: str | None = None,
        request_headers: dict[str, str] | None = None,
        params: dict[str, Any] | None = None,
        request_json: Any = None,
        request_content: Any = None
    ) -> httpx.Response:

        request = httpx.Request(
            method=method.upper(),
            url=url,
            headers=request_headers,
            params=params,
            json=request_json,
            content=request_content
        )

        return httpx.Response(
            status_code=status_code,
            json=json_data if json_data is not None else None,
            headers=response_headers,
            text=text,
            request=request
        )
    
    @staticmethod
    def mock_method(
        target: Any,
        method_name: str,
        return_value: Any = None,
        side_effect: Any = None
    ) -> Mock:

        mocked_method = Mock(
            return_value=return_value,
            side_effect=side_effect
        )

        setattr(target, method_name, mocked_method)

        return mocked_method
    
    @staticmethod
    def set_responses(
        mocked_method: Mock,
        responses: list[Any]
    ) -> Mock:

        mocked_method.side_effect = responses

        return mocked_method
    
    @staticmethod
    def raise_exception(
        mocked_method: Mock,
        exception: Exception
    ) -> Mock:

        mocked_method.side_effect = exception

        return mocked_method
    
    @staticmethod
    def mock_dynamic_response(
        target: Any,
        method_name: str,
        response_factory: Callable
    ) -> Mock:

        mocked_method = Mock(side_effect=response_factory)

        setattr(target, method_name, mocked_method)

        return mocked_method
    
    @staticmethod
    def assert_request_called_with(
        mocked_method: Mock,
        method: str,
        url: str,
        *,
        headers: Any = _UNSET,
        params: Any = _UNSET,
        json_data: Any = _UNSET
    ) -> None:

        if not mocked_method.called:
            raise AssertionError("Mocked method was never called")

        call_args = mocked_method.call_args

        actual_args = call_args.args
        actual_kwargs = call_args.kwargs

        actual_method = (
            actual_args[0]
            if len(actual_args) > 0
            else actual_kwargs.get("method")
        )

        actual_url = (
            actual_args[1]
            if len(actual_args) > 1
            else actual_kwargs.get("url")
        )

        if actual_method is None or actual_method.upper() != method.upper():
            raise AssertionError(
                f"Expected method {method}, got {actual_method}"
            )

        if actual_url is None or str(actual_url) != url:
            raise AssertionError(
                f"Expected URL {url}, got {actual_url}"
            )

        expected_values = {
            "headers": headers,
            "params": params,
            "json": json_data
        }

        for key, expected in expected_values.items():
            if expected is _UNSET:
                continue

            actual = actual_kwargs.get(key, _UNSET)

            if actual != expected:
                raise AssertionError(
                    f"Expected {key}={expected}, got {actual}"
                )
