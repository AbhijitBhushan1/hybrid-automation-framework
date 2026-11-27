
import json
from pathlib import Path

import httpx
import pytest
from jsonschema import Draft202012Validator

from api_framework.validators.json_schema_validator import (
    JsonSchemaValidator
)


SCHEMA_PATH = (
    Path(__file__).resolve().parents[2]
    / "test-data"
    / "schemas"
    / "users_schema.json"
)


@pytest.fixture(scope="module")
def users_schema():

    with SCHEMA_PATH.open(encoding="utf-8") as file:
        schema = json.load(file)

    Draft202012Validator.check_schema(schema)

    return schema


# --------------------------------------------------
# Live API Schema Validation
# --------------------------------------------------

def test_users_api_response_matches_schema():

    response = httpx.get(
        "https://dummyjson.com/users",
        timeout=15
    )

    response.raise_for_status()

    validator = JsonSchemaValidator(SCHEMA_PATH)

    errors = validator.validate(response.json())

    if errors:
        pytest.fail(
            "Users API schema validation failed:\n"
            + "\n".join(errors)
        )


# --------------------------------------------------
# Negative Schema Validation Tests
# --------------------------------------------------

def test_users_schema_rejects_unexpected_root_property(users_schema):

    response = {
        "users": [],
        "total": 0,
        "skip": 0,
        "limit": 30,
        "unexpectedField": "not allowed"
    }

    validator = Draft202012Validator(users_schema)

    errors = list(validator.iter_errors(response))

    unexpected_property_errors = [
        error
        for error in errors
        if error.validator == "additionalProperties"
    ]

    assert unexpected_property_errors, (
        "Expected an additionalProperties validation error"
    )

    assert any(
        list(error.absolute_path) == []
        for error in unexpected_property_errors
    ), "Expected unexpected property error at root level"


def test_users_schema_rejects_missing_required_property(users_schema):

    response = {
        "users": [],
        "skip": 0,
        "limit": 30
    }

    validator = Draft202012Validator(users_schema)

    errors = list(validator.iter_errors(response))

    missing_property_errors = [
        error
        for error in errors
        if error.validator == "required"
    ]

    assert missing_property_errors, (
        "Expected a required property validation error"
    )

    assert any(
        "total" in error.message
        for error in missing_property_errors
    ), "Expected missing property: total"


def test_users_schema_rejects_wrong_data_type(users_schema):

    response = {
        "users": [],
        "total": "zero",
        "skip": 0,
        "limit": 30
    }

    validator = Draft202012Validator(users_schema)

    errors = list(validator.iter_errors(response))

    type_errors = [
        error
        for error in errors
        if error.validator == "type"
    ]

    assert type_errors, "Expected a type validation error"

    assert any(
        list(error.absolute_path) == ["total"]
        for error in type_errors
    ), "Expected type error at total field"


def test_users_schema_rejects_unexpected_nested_property(users_schema):

    response = {
        "users": [
            {
                "hair": {
                    "color": "Brown",
                    "type": "Curly",
                    "style": "Short"
                }
            }
        ],
        "total": 1,
        "skip": 0,
        "limit": 30
    }

    validator = Draft202012Validator(users_schema)

    errors = list(validator.iter_errors(response))

    unexpected_property_errors = [
        error
        for error in errors
        if error.validator == "additionalProperties"
    ]

    assert unexpected_property_errors, (
        "Expected an additionalProperties validation error"
    )

    error_paths = [
        list(error.absolute_path)
        for error in unexpected_property_errors
    ]

    assert ["users", 0, "hair"] in error_paths, (
        "Expected unexpected property error inside users[0].hair"
    )
