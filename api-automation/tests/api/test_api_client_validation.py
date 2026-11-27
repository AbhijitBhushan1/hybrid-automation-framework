
import json

import httpx
import pytest

from pydantic import BaseModel, ValidationError

from api_framework.core.api_client import ApiClient


class User(BaseModel):
    name: str
    age: int


@pytest.fixture
def api_client_with_requests():

    captured_requests = []

    def mock_handler(request):

        captured_requests.append(request)

        return httpx.Response(
            status_code=201,
            json={
                "received": json.loads(request.content)
            },
            request=request
        )

    transport = httpx.MockTransport(mock_handler)

    client = ApiClient(
        base_url="https://example.com"
    )

    client.close()

    client.client = httpx.Client(
        base_url="https://example.com",
        transport=transport
    )

    yield client, captured_requests

    client.close()


def test_post_validates_and_sends_valid_payload(
    api_client_with_requests
):

    client, captured_requests = api_client_with_requests

    payload = {
        "name": "Abhijit",
        "age": 36
    }

    response = client.post(
        endpoint="/users",
        payload=payload,
        request_model=User
    )

    assert response.status_code == 201

    assert response.json()["received"] == {
        "name": "Abhijit",
        "age": 36
    }

    assert len(captured_requests) == 1


def test_post_rejects_invalid_payload_before_request(
    api_client_with_requests
):

    client, captured_requests = api_client_with_requests

    payload = {
        "name": "Abhijit",
        "age": "thirty-six"
    }

    with pytest.raises(ValidationError):
        client.post(
            endpoint="/users",
            payload=payload,
            request_model=User
        )

    assert len(captured_requests) == 0


def test_post_rejects_numeric_string_in_strict_mode(
    api_client_with_requests
):

    client, captured_requests = api_client_with_requests

    payload = {
        "name": "Abhijit",
        "age": "36"
    }

    with pytest.raises(ValidationError):
        client.post(
            endpoint="/users",
            payload=payload,
            request_model=User,
            strict=True
        )

    assert len(captured_requests) == 0


def test_post_accepts_integer_in_strict_mode(
    api_client_with_requests
):

    client, captured_requests = api_client_with_requests

    payload = {
        "name": "Abhijit",
        "age": 36
    }

    response = client.post(
        endpoint="/users",
        payload=payload,
        request_model=User,
        strict=True
    )

    assert response.status_code == 201

    assert response.json()["received"]["age"] == 36

    assert len(captured_requests) == 1


def test_post_without_request_model_preserves_existing_behavior(
    api_client_with_requests
):

    client, captured_requests = api_client_with_requests

    payload = {
        "name": "Abhijit",
        "age": "36"
    }

    response = client.post(
        endpoint="/users",
        payload=payload
    )

    assert response.status_code == 201

    assert response.json()["received"] == payload

    assert len(captured_requests) == 1
