
from pathlib import Path

import pytest

from api_framework.core.api_client import ApiClient
from api_framework.validators.json_schema_validator import (
    JsonSchemaValidator
)


SCHEMA_PATH = (
    Path(__file__).resolve().parents[2]
    / "test-data"
    / "schemas"
    / "users_schema.json"
)


def test_get_users_api_and_validate_response():

    # --------------------------------------------------
    # Step 1: Create API client
    # --------------------------------------------------

    client = ApiClient(
        base_url="https://dummyjson.com",
        timeout=15
    )

    try:

        # --------------------------------------------------
        # Step 2: Call Users API
        # --------------------------------------------------

        response = client.get("/users")

        # --------------------------------------------------
        # Step 3: Assert HTTP response
        # --------------------------------------------------

        assert response.status_code == 200, (
            f"Expected status 200 but received {response.status_code}"
        )

        response_data = response.json()

        # --------------------------------------------------
        # Step 4: Assert response-level values
        # --------------------------------------------------

        assert "users" in response_data
        assert isinstance(response_data["users"], list)

        assert response_data["total"] > 0, (
            "Expected total users count to be greater than zero"
        )

        assert len(response_data["users"]) > 0, (
            "Users list should not be empty"
        )

        assert response_data["limit"] > 0

        # --------------------------------------------------
        # Step 5: Assert first user's required values
        # --------------------------------------------------

        first_user = response_data["users"][0]

        assert first_user["id"] > 0

        assert first_user["firstName"].strip(), (
            "First name should not be empty"
        )

        assert first_user["lastName"].strip(), (
            "Last name should not be empty"
        )

        assert "@" in first_user["email"], (
            "User email should contain @"
        )

        assert first_user["age"] > 0

        # --------------------------------------------------
        # Step 6: Validate complete response against schema
        # --------------------------------------------------

        validator = JsonSchemaValidator(SCHEMA_PATH)

        errors = validator.validate(response_data)

        assert not errors, (
            "Users API schema validation failed:\n"
            + "\n".join(errors)
        )

    finally:
        # --------------------------------------------------
        # Step 7: Close API client
        # --------------------------------------------------

        client.close()

def test_get_users_api_and_validate_response(
    api_client,
    users_schema_validator
):

    # Step 1: Call Users API
    response = api_client.get("/users")

    # Step 2: Assert HTTP response
    assert response.status_code == 200, (
        f"Expected status 200 but received {response.status_code}"
    )

    response_data = response.json()

    # Step 3: Assert response-level values
    assert "users" in response_data
    assert isinstance(response_data["users"], list)
    assert response_data["total"] > 0
    assert len(response_data["users"]) > 0
    assert response_data["limit"] > 0

    # Step 4: Assert first user's required values
    first_user = response_data["users"][0]

    assert first_user["id"] > 0
    assert first_user["firstName"].strip()
    assert first_user["lastName"].strip()
    assert "@" in first_user["email"]
    assert first_user["age"] > 0

    # Step 5: Validate complete response against JSON Schema
    errors = users_schema_validator.validate(response_data)
    assert not errors, (
        "Users API schema validation failed:\n"
        + "\n".join(errors)
    )

