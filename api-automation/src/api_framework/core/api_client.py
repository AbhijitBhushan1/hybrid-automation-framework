
import httpx
import time
import mimetypes

from pathlib import Path
from typing import Any
from time import perf_counter
from pydantic import BaseModel

from api_framework.validators.request_validator import RequestValidator

from api_framework.auth.base_auth import BaseAuth
from api_framework.utils.log_masker import mask_sensitive_data
from api_framework.utils.logger import get_logger
from api_framework.core.retry_policy import RetryPolicy


logger = get_logger(__name__)


class ApiClient:

    def __init__(
        self,
        base_url: str,
        timeout: float = 30,
        headers: dict[str, str] | None = None,
        auth: BaseAuth | None = None,
        retry_config: dict[str, Any] | None = None
    ):

        self.base_url = base_url.rstrip("/")
        self.timeout = timeout
        self.auth = auth

        # Let HTTPX set Content-Type per request. A global application/json
        # header would break multipart uploads by suppressing its boundary.
        client_headers = httpx.Headers(headers or {})
        client_headers.pop("Content-Type", None)

        self.client = httpx.Client(
            base_url=self.base_url,
            timeout=self.timeout,
            headers=client_headers,
        )

        # Rate limit configuration
        rate_limit_config = (
            retry_config or {}
        ).get("rate_limit", {})

        self.rate_limit_enabled = rate_limit_config.get(
            "enabled", False
        )

        self.retry_methods = {
            method.upper()
            for method in rate_limit_config.get(
                "retry_methods", ["GET"]
            )
        }

        self.retry_policy = None

        if self.rate_limit_enabled:
            self.retry_policy = RetryPolicy(
                max_retries=rate_limit_config.get("max_retries", 3),
                base_delay=rate_limit_config.get("base_delay", 1),
                max_delay=rate_limit_config.get("max_delay", 30)
            )

    # --------------------------------------------------
    # Authentication Helper
    # --------------------------------------------------

    def _get_auth_headers(self) -> dict[str, str]:

        if self.auth is None:
            return {}

        return self.auth.authenticate()

    # --------------------------------------------------
    # Common Request Helpers
    # --------------------------------------------------

    def _prepare_headers(self, kwargs: dict) -> dict[str, str]:

        auth_headers = self._get_auth_headers()

        custom_headers = kwargs.pop("headers", {}) or {}

        return {
            **auth_headers,
            **custom_headers
        }

    def _validate_request_payload(
        self,
        payload: Any,
        request_model: type[BaseModel] | None,
        strict: bool = False
    ) -> Any:

        if request_model is None:
            return payload

        validated_model = RequestValidator.validate(
            payload=payload,
            model=request_model,
            strict=strict
        )

        return validated_model.model_dump(
            mode="json",
            by_alias=True
        )


    # --------------------------------------------------
    # Common Request Execution
    # --------------------------------------------------

    def _rewind_upload_files(self, kwargs: dict[str, Any]) -> None:
        """Reset upload streams before an authentication or rate-limit retry."""
        files = kwargs.get("files")
        if not files:
            return

        file_items = files.values() if isinstance(files, dict) else files

        for file_item in file_items:
            file_handle = (
                file_item[1]
                if isinstance(file_item, tuple) and len(file_item) > 1
                else file_item
            )

            if hasattr(file_handle, "seek"):
                file_handle.seek(0)

    def _send_request(
        self,
        method: str,
        endpoint: str,
        request_headers: dict[str, str],
        **kwargs: Any
    ) -> httpx.Response:

        response = self.client.request(
            method,
            endpoint,
            headers=request_headers,
            **kwargs
        )

        # --------------------------------------------------
        # Handle 401: Refresh Bearer token and retry once
        # --------------------------------------------------

        if response.status_code == 401 and self.auth is not None:

            authorization = request_headers.get("Authorization", "")

            if authorization.startswith("Bearer "):

                failed_access_token = authorization.removeprefix(
                    "Bearer "
                )

                refresh_method = getattr(
                    self.auth,
                    "refresh_after_unauthorized",
                    None
                )

                if refresh_method is not None:

                    logger.warning(
                        "%s received 401. Refreshing token and retrying once.",
                        method
                    )

                    new_access_token = refresh_method(
                        failed_access_token
                    )

                    retry_headers = {
                        **request_headers,
                        "Authorization": f"Bearer {new_access_token}"
                    }

                    self._rewind_upload_files(kwargs)

                    response = self.client.request(
                        method,
                        endpoint,
                        headers=retry_headers,
                        **kwargs
                    )

                    request_headers = retry_headers

        # --------------------------------------------------
        # Handle 429: Rate Limit Retry
        # --------------------------------------------------

        if (
            self.rate_limit_enabled
            and self.retry_policy is not None
            and method.upper() in self.retry_methods
        ):

            retry_attempt = 0

            while response.status_code == 429:

                if retry_attempt >= self.retry_policy.max_retries:

                    logger.warning(
                        "%s reached maximum 429 retries (%s).",
                        method,
                        self.retry_policy.max_retries
                    )

                    break

                retry_attempt += 1

                retry_after = self.retry_policy.get_retry_after(
                    response.headers.get("Retry-After")
                )

                if retry_after is not None:
                    delay = retry_after
                else:
                    delay = self.retry_policy.get_backoff_delay(
                        retry_attempt
                    )

                logger.warning(
                    "%s received 429. Retry attempt %s/%s after %.2f seconds.",
                    method,
                    retry_attempt,
                    self.retry_policy.max_retries,
                    delay
                )

                time.sleep(delay)

                self._rewind_upload_files(kwargs)

                response = self.client.request(
                    method,
                    endpoint,
                    headers=request_headers,
                    **kwargs
                )

        return response

    # --------------------------------------------------
    # Endpoint Formatting
    # --------------------------------------------------

    def _format_endpoint(
        self,
        endpoint: str,
        path_params: dict[str, Any] | None = None
    ) -> str:

        if path_params is not None:
            try:
                endpoint = endpoint.format(**path_params)

            except KeyError as error:
                raise ValueError(
                    f"missing path params: {error}"
                ) from error

        return endpoint

    # --------------------------------------------------
    # Response Logging
    # --------------------------------------------------

    def _log_response(
        self,
        method: str,
        endpoint: str,
        response: httpx.Response,
        start_time: float
    ) -> None:

        logger.info(
            "%s response received | status=%s",
            method,
            response.status_code
        )

        try:
            response_body = response.json()

            safe_response_body = mask_sensitive_data(
                response_body
            )

            logger.debug(
                "%s response body | body=%s",
                method,
                safe_response_body
            )

        except ValueError:
            logger.debug(
                "%s response body is not valid JSON",
                method
            )

        execution_time = perf_counter() - start_time

        logger.info(
            "%s request completed | endpoint=%s | status=%s | time=%.3f seconds",
            method,
            endpoint,
            response.status_code,
            execution_time
        )

    # --------------------------------------------------
    # GET
    # --------------------------------------------------

    def get(
        self,
        endpoint: str,
        path_params: dict[str, Any] | None = None,
        params: dict[str, Any] | None = None,
        **kwargs: Any
    ) -> httpx.Response:

        endpoint = self._format_endpoint(
            endpoint,
            path_params
        )

        logger.info(
            "GET request started | endpoint=%s",
            endpoint
        )

        start_time = perf_counter()

        request_headers = self._prepare_headers(kwargs)

        header_names = (
            set(self.client.headers.keys())
            | set(request_headers.keys())
        )

        logger.debug(
            "GET request headers | names=%s",
            sorted(header_names)
        )

        safe_params = mask_sensitive_data(params or {})

        logger.debug(
            "GET query parameters | params=%s",
            safe_params
        )

        try:
            response = self._send_request(
                method="GET",
                endpoint=endpoint,
                request_headers=request_headers,
                params=params,
                **kwargs
            )

            self._log_response(
                "GET",
                endpoint,
                response,
                start_time
            )

            return response

        except httpx.RequestError:
            execution_time = perf_counter() - start_time

            logger.exception(
                "GET request failed | endpoint=%s | time=%.3f seconds",
                endpoint,
                execution_time
            )

            raise

    # --------------------------------------------------
    # POST
    # --------------------------------------------------

    def post(
        self,
        endpoint: str,
        path_params: dict[str, Any] | None = None,
        params: dict[str, Any] | None = None,
        payload: Any = None,
        *,
        request_model: type[BaseModel] | None = None,
        strict: bool = False,
        **kwargs: Any
    ) -> httpx.Response:

        endpoint = self._format_endpoint(
            endpoint,
            path_params
        )

        logger.info(
            "POST request started | endpoint=%s",
            endpoint
        )

        start_time = perf_counter()

        # Validate payload before authentication and HTTP execution.
        payload = self._validate_request_payload(
            payload=payload,
            request_model=request_model,
            strict=strict
        )

        request_headers = self._prepare_headers(kwargs)

        header_names = (
            set(self.client.headers.keys())
            | set(request_headers.keys())
        )

        logger.debug(
            "POST request headers | names=%s",
            sorted(header_names)
        )

        safe_params = mask_sensitive_data(params or {})
        safe_payload = mask_sensitive_data(payload or {})

        logger.debug(
            "POST query parameters | params=%s",
            safe_params
        )

        logger.debug(
            "POST request payload | payload=%s",
            safe_payload
        )

        try:
            response = self._send_request(
                method="POST",
                endpoint=endpoint,
                request_headers=request_headers,
                json=payload,
                params=params,
                **kwargs
            )

            self._log_response(
                "POST",
                endpoint,
                response,
                start_time
            )

            return response

        except httpx.RequestError:
            execution_time = perf_counter() - start_time

            logger.exception(
                "POST request failed | endpoint=%s | time=%.3f seconds",
                endpoint,
                execution_time
            )

            raise

    # --------------------------------------------------
    # PUT
    # --------------------------------------------------

    def put(
        self,
        endpoint: str,
        path_params: dict[str, Any] | None = None,
        params: dict[str, Any] | None = None,
        payload: Any = None,
        *,
        request_model: type[BaseModel] | None = None,
        strict: bool = False,
        **kwargs: Any
    ) -> httpx.Response:

        endpoint = self._format_endpoint(
            endpoint,
            path_params
        )

        logger.info(
            "PUT request started | endpoint=%s",
            endpoint
        )

        start_time = perf_counter()

        # Validate payload before authentication and HTTP execution.
        payload = self._validate_request_payload(
            payload=payload,
            request_model=request_model,
            strict=strict
        )

        request_headers = self._prepare_headers(kwargs)

        header_names = (
            set(self.client.headers.keys())
            | set(request_headers.keys())
        )

        logger.debug(
            "PUT request headers | names=%s",
            sorted(header_names)
        )

        safe_params = mask_sensitive_data(params or {})
        safe_payload = mask_sensitive_data(payload or {})

        logger.debug(
            "PUT query parameters | params=%s",
            safe_params
        )

        logger.debug(
            "PUT request payload | payload=%s",
            safe_payload
        )

        try:
            response = self._send_request(
                method="PUT",
                endpoint=endpoint,
                request_headers=request_headers,
                json=payload,
                params=params,
                **kwargs
            )

            self._log_response(
                "PUT",
                endpoint,
                response,
                start_time
            )

            return response

        except httpx.RequestError:
            execution_time = perf_counter() - start_time

            logger.exception(
                "PUT request failed | endpoint=%s | time=%.3f seconds",
                endpoint,
                execution_time
            )

            raise

    # --------------------------------------------------
    # PATCH
    # --------------------------------------------------

    def patch(
        self,
        endpoint: str,
        path_params: dict[str, Any] | None = None,
        params: dict[str, Any] | None = None,
        payload: Any = None,
        *,
        request_model: type[BaseModel] | None = None,
        strict: bool = False,
        **kwargs: Any
    ) -> httpx.Response:

        endpoint = self._format_endpoint(
            endpoint,
            path_params
        )

        logger.info(
            "PATCH request started | endpoint=%s",
            endpoint
        )

        start_time = perf_counter()

        # Validate payload before authentication and HTTP execution.
        payload = self._validate_request_payload(
            payload=payload,
            request_model=request_model,
            strict=strict
        )

        request_headers = self._prepare_headers(kwargs)

        header_names = (
            set(self.client.headers.keys())
            | set(request_headers.keys())
        )

        logger.debug(
            "PATCH request headers | names=%s",
            sorted(header_names)
        )

        safe_params = mask_sensitive_data(params or {})
        safe_payload = mask_sensitive_data(payload or {})

        logger.debug(
            "PATCH query parameters | params=%s",
            safe_params
        )

        logger.debug(
            "PATCH request payload | payload=%s",
            safe_payload
        )

        try:
            response = self._send_request(
                method="PATCH",
                endpoint=endpoint,
                request_headers=request_headers,
                json=payload,
                params=params,
                **kwargs
            )

            self._log_response(
                "PATCH",
                endpoint,
                response,
                start_time
            )

            return response

        except httpx.RequestError:
            execution_time = perf_counter() - start_time

            logger.exception(
                "PATCH request failed | endpoint=%s | time=%.3f seconds",
                endpoint,
                execution_time
            )

            raise

    # --------------------------------------------------
    # DELETE
    # --------------------------------------------------

    def delete(
        self,
        endpoint: str,
        path_params: dict[str, Any] | None = None,
        params: dict[str, Any] | None = None,
        **kwargs: Any
    ) -> httpx.Response:

        endpoint = self._format_endpoint(
            endpoint,
            path_params
        )

        logger.info(
            "DELETE request started | endpoint=%s",
            endpoint
        )

        start_time = perf_counter()

        request_headers = self._prepare_headers(kwargs)

        header_names = (
            set(self.client.headers.keys())
            | set(request_headers.keys())
        )

        logger.debug(
            "DELETE request headers | names=%s",
            sorted(header_names)
        )

        safe_params = mask_sensitive_data(params or {})

        logger.debug(
            "DELETE query parameters | params=%s",
            safe_params
        )

        try:
            response = self._send_request(
                method="DELETE",
                endpoint=endpoint,
                request_headers=request_headers,
                params=params,
                **kwargs
            )

            self._log_response(
                "DELETE",
                endpoint,
                response,
                start_time
            )

            return response

        except httpx.RequestError:
            execution_time = perf_counter() - start_time

            logger.exception(
                "DELETE request failed | endpoint=%s | time=%.3f seconds",
                endpoint,
                execution_time
            )

            raise


    # --------------------------------------------------
    # File Upload
    # --------------------------------------------------

    def upload_file(
        self,
        endpoint: str,
        file_path: str | Path,
        field_name: str = "file",
        path_params: dict[str, Any] | None = None,
        params: dict[str, Any] | None = None,
        data: dict[str, Any] | None = None,
        content_type: str | None = None,
        **kwargs: Any
    ) -> httpx.Response:
        """
        Upload a file using multipart/form-data.

        Do not manually set Content-Type. HTTPX generates the multipart
        Content-Type header with its required boundary.
        """
        endpoint = self._format_endpoint(endpoint, path_params)
        source = Path(file_path)

        if not source.exists():
            raise FileNotFoundError(f"Upload file does not exist: {source}")

        if not source.is_file():
            raise ValueError(f"Upload path is not a file: {source}")

        detected_content_type = (
            content_type
            or mimetypes.guess_type(source.name)[0]
            or "application/octet-stream"
        )

        logger.info(
            "FILE UPLOAD started | endpoint=%s | filename=%s",
            endpoint,
            source.name
        )

        start_time = perf_counter()
        request_headers = self._prepare_headers(kwargs)

        # Multipart Content-Type must be generated by HTTPX with its boundary.
        request_headers = {
            name: value
            for name, value in request_headers.items()
            if name.lower() != "content-type"
        }

        try:
            with source.open("rb") as file_handle:
                files = {
                    field_name: (
                        source.name,
                        file_handle,
                        detected_content_type
                    )
                }

                response = self._send_request(
                    method="POST",
                    endpoint=endpoint,
                    request_headers=request_headers,
                    files=files,
                    data=data,
                    params=params,
                    **kwargs
                )

            self._log_response(
                "FILE UPLOAD",
                endpoint,
                response,
                start_time
            )

            return response

        except httpx.RequestError:
            execution_time = perf_counter() - start_time
            logger.exception(
                "FILE UPLOAD failed | endpoint=%s | time=%.3f seconds",
                endpoint,
                execution_time
            )
            raise

    # --------------------------------------------------
    # File Download
    # --------------------------------------------------

    def download_file(
        self,
        endpoint: str,
        destination: str | Path,
        path_params: dict[str, Any] | None = None,
        params: dict[str, Any] | None = None,
        **kwargs: Any
    ) -> Path:
        """
        Download a response body and save it as a local binary file.

        Raises httpx.HTTPStatusError for non-success HTTP responses.
        """
        endpoint = self._format_endpoint(endpoint, path_params)
        destination_path = Path(destination)

        logger.info(
            "FILE DOWNLOAD started | endpoint=%s | destination=%s",
            endpoint,
            destination_path
        )

        start_time = perf_counter()
        request_headers = self._prepare_headers(kwargs)

        try:
            response = self._send_request(
                method="GET",
                endpoint=endpoint,
                request_headers=request_headers,
                params=params,
                **kwargs
            )

            # Do not save an error response as if it were a downloaded file.
            response.raise_for_status()

            destination_path.parent.mkdir(
                parents=True,
                exist_ok=True
            )
            destination_path.write_bytes(response.content)

            execution_time = perf_counter() - start_time

            logger.info(
                "FILE DOWNLOAD completed | endpoint=%s | status=%s | bytes=%s | time=%.3f seconds",
                endpoint,
                response.status_code,
                len(response.content),
                execution_time
            )

            return destination_path

        except (httpx.RequestError, httpx.HTTPStatusError):
            execution_time = perf_counter() - start_time
            logger.exception(
                "FILE DOWNLOAD failed | endpoint=%s | time=%.3f seconds",
                endpoint,
                execution_time
            )
            raise

    # --------------------------------------------------
    # Close Client
    # --------------------------------------------------

    def close(self) -> None:

        self.client.close()
