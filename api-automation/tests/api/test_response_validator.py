
import httpx
import pytest

from pydantic import BaseModel, ValidationError

from api_framework.validators.response_validator import ResponseValidator


class UserResponse(BaseModel):
    id: int
    name: str
    age: int


@pytest.fixture
def response():
    return httpx.Response(
        status_code=200,
        headers={"Content-Type": "application/json"},
        json={"id": 1, "name": "Test User", "age": 30}
    )


def test_validate_status_success(response):
    ResponseValidator.validate_status(response, 200)


def test_validate_status_failure(response):
    with pytest.raises(AssertionError):
        ResponseValidator.validate_status(response, 201)


def test_validate_headers_success(response):
    ResponseValidator.validate_headers(
        response,
        {"Content-Type": "application/json"}
    )


def test_validate_headers_failure(response):
    with pytest.raises(AssertionError):
        ResponseValidator.validate_headers(
            response,
            {"Content-Type": "text/plain"}
        )


def test_validate_body_returns_json(response):
    body = ResponseValidator.validate_body(response)

    assert body["id"] == 1
    assert body["name"] == "Test User"


def test_validate_body_with_pydantic_model(response):
    user = ResponseValidator.validate_body(
        response,
        model=UserResponse
    )

    assert isinstance(user, UserResponse)
    assert user.id == 1


def test_validate_body_rejects_invalid_data():
    response = httpx.Response(
        200,
        json={"id": "invalid", "name": "Test", "age": 30}
    )

    with pytest.raises(ValidationError):
        ResponseValidator.validate_body(
            response,
            model=UserResponse
        )


def test_validate_body_strict_mode():
    response = httpx.Response(
        200,
        json={"id": "1", "name": "Test", "age": 30}
    )

    with pytest.raises(ValidationError):
        ResponseValidator.validate_body(
            response,
            model=UserResponse,
            strict=True
        )


def test_combined_response_validation(response):
    user = ResponseValidator.validate(
        response=response,
        expected_status=200,
        expected_headers={"Content-Type": "application/json"},
        response_model=UserResponse
    )

    assert isinstance(user, UserResponse)
    assert user.id == 1
