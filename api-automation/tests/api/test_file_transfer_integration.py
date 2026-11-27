"""
Live integration tests for ApiClient file upload/download.

These tests call httpbin.org and require an active internet connection.
Run explicitly with:
    pytest tests/api/test_file_transfer_integration_fixed.py -v
"""

import pytest

from api_framework.core.api_client import ApiClient


@pytest.fixture(scope="module")
def live_api_client():
    client = ApiClient(
        base_url="https://httpbin.org",
        timeout=30
    )
    yield client
    client.close()


def test_file_upload_integration(live_api_client, tmp_path):
    upload_content = "Real multipart upload integration test."
    upload_file = tmp_path / "integration-upload.txt"
    upload_file.write_text(upload_content, encoding="utf-8")

    response = live_api_client.upload_file(
        endpoint="/post",
        file_path=upload_file,
        data={"purpose": "api-framework-integration-test"}
    )

    assert response.status_code == 200

    response_body = response.json()

    # httpbin returns uploaded content under the multipart field name ("file"),
    # not under the local filename.
    assert response_body["files"]["file"] == upload_content
    assert response_body["form"]["purpose"] == "api-framework-integration-test"


def test_file_download_integration(live_api_client, tmp_path):
    expected_size = 256
    destination = tmp_path / "downloads" / "httpbin-download.bin"

    returned_path = live_api_client.download_file(
        endpoint=f"/bytes/{expected_size}",
        destination=destination
    )

    assert returned_path == destination
    assert destination.is_file()
    assert destination.stat().st_size == expected_size
