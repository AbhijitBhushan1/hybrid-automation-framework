
import pytest

from pydantic import BaseModel, ValidationError

from api_framework.validators.request_validator import RequestValidator


class User(BaseModel):
    name: str
    age: int


def test_request_validator_accepts_valid_payload():

    payload = {
        "name": "Abhijit",
        "age": 36
    }

    result = RequestValidator.validate(payload, User)

    assert isinstance(result, User)
    assert result.name == "Abhijit"
    assert result.age == 36


def test_request_validator_converts_numeric_string_to_integer():

    payload = {
        "name": "Abhijit",
        "age": "36"
    }

    result = RequestValidator.validate(payload, User)

    assert result.age == 36
    assert isinstance(result.age, int)


def test_request_validator_rejects_invalid_age():

    payload = {
        "name": "Abhijit",
        "age": "thirty-six"
    }

    with pytest.raises(ValidationError):
        RequestValidator.validate(payload, User)


def test_request_validator_rejects_missing_required_field():

    payload = {
        "name": "Abhijit"
    }

    with pytest.raises(ValidationError):
        RequestValidator.validate(payload, User)


def test_request_validator_rejects_numeric_string_in_strict_mode():

    payload = {
        "name": "Abhijit",
        "age": "36"
    }

    with pytest.raises(ValidationError):
        RequestValidator.validate(
            payload,
            User,
            strict=True
        )


def test_request_validator_accepts_integer_in_strict_mode():

    payload = {
        "name": "Abhijit",
        "age": 36
    }

    result = RequestValidator.validate(
        payload,
        User,
        strict=True
    )

    assert result.age == 36
    assert isinstance(result.age, int)
