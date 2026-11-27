import httpx
import pytest
from pydantic import BaseModel, ValidationError

from api_framework.core.api_client import ApiClient
from api_framework.mock.mock_service import MockService


BASE_URL = "https://example.com"


class UserRequest(BaseModel):
    name: str
    age: int


@pytest.fixture
def api_client_with_mocked_request():
    client = ApiClient(base_url=BASE_URL)

    def response_factory(method, endpoint, **kwargs):
        # ApiClient passes a relative endpoint to httpx.Client.request.
        url = f"{BASE_URL}{endpoint}"

        return MockService.create_response(
            method=method,
            url=url,
            status_code=200,
            json_data={"success": True},
            request_headers=kwargs.get("headers"),
            params=kwargs.get("params"),
            request_json=kwargs.get("json")
        )

    mocked_request = MockService.mock_dynamic_response(
        target=client.client,
        method_name="request",
        response_factory=response_factory
    )

    yield client, mocked_request

    client.close()


def test_put_validates_and_sends_valid_payload(api_client_with_mocked_request):
    client, mocked_request = api_client_with_mocked_request

    response = client.put(
        "/users/1",
        payload={"name": "Abhijit", "age": 36},
        request_model=UserRequest
    )

    assert response.status_code == 200
    MockService.assert_request_called_with(
        mocked_request,
        method="PUT",
        url="/users/1",
        json_data={"name": "Abhijit", "age": 36}
    )


def test_put_rejects_invalid_payload_before_request(api_client_with_mocked_request):
    client, mocked_request = api_client_with_mocked_request

    with pytest.raises(ValidationError):
        client.put(
            "/users/1",
            payload={"name": "Abhijit", "age": "thirty-six"},
            request_model=UserRequest
        )

    mocked_request.assert_not_called()


def test_put_rejects_numeric_string_in_strict_mode(api_client_with_mocked_request):
    client, mocked_request = api_client_with_mocked_request

    with pytest.raises(ValidationError):
        client.put(
            "/users/1",
            payload={"name": "Abhijit", "age": "36"},
            request_model=UserRequest,
            strict=True
        )

    mocked_request.assert_not_called()


def test_patch_validates_and_sends_valid_payload(api_client_with_mocked_request):
    client, mocked_request = api_client_with_mocked_request

    response = client.patch(
        "/users/1",
        payload={"name": "Abhijit", "age": 36},
        request_model=UserRequest
    )

    assert response.status_code == 200
    MockService.assert_request_called_with(
        mocked_request,
        method="PATCH",
        url="/users/1",
        json_data={"name": "Abhijit", "age": 36}
    )


def test_patch_rejects_invalid_payload_before_request(api_client_with_mocked_request):
    client, mocked_request = api_client_with_mocked_request

    with pytest.raises(ValidationError):
        client.patch(
            "/users/1",
            payload={"name": "Abhijit", "age": "thirty-six"},
            request_model=UserRequest
        )

    mocked_request.assert_not_called()


def test_patch_rejects_numeric_string_in_strict_mode(api_client_with_mocked_request):
    client, mocked_request = api_client_with_mocked_request

    with pytest.raises(ValidationError):
        client.patch(
            "/users/1",
            payload={"name": "Abhijit", "age": "36"},
            request_model=UserRequest,
            strict=True
        )

    mocked_request.assert_not_called()


#/Users/abhijitbhushan/Documents/hybrid-automation-framework/api-automation/tests/api/test_apiclient_put_and_patch_validation.py