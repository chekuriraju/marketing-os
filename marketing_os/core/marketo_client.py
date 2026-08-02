import os
import time
from typing import Any, Dict, Optional

import requests
from requests.exceptions import RequestException


class MarketoApiError(Exception):
    def __init__(self, message: str, status_code: Optional[int] = None, response: Optional[Any] = None):
        super().__init__(message)
        self.status_code = status_code
        self.response = response


class MarketoTokenManager:
    def __init__(self, base_url: str, client_id: str, client_secret: str):
        self.base_url = base_url.rstrip("/")
        self.client_id = client_id
        self.client_secret = client_secret
        self.access_token: Optional[str] = None
        self.token_expiry: float = 0.0

    def get_token(self) -> str:
        if self.access_token and time.time() < self.token_expiry:
            return self.access_token

        identity_url = self._build_identity_url()
        try:
            response = requests.get(
                f"{identity_url}/oauth/token",
                params={
                    "grant_type": "client_credentials",
                    "client_id": self.client_id,
                    "client_secret": self.client_secret,
                },
                timeout=30,
            )
            response.raise_for_status()
            data = response.json()
        except RequestException as exc:
            raise MarketoApiError(
                "Failed to authenticate with Marketo",
                status_code=getattr(exc.response, "status_code", None),
                response=getattr(exc.response, "text", None),
            ) from exc

        self.access_token = data.get("access_token")
        if not self.access_token:
            raise MarketoApiError("Marketo token response did not include access_token")

        expires_in = int(data.get("expires_in", 0))
        self.token_expiry = time.time() + max(expires_in - 60, 0)
        return self.access_token

    def _build_identity_url(self) -> str:
        if self.base_url.endswith("/rest"):
            base = self.base_url[: -len("/rest")]
        else:
            base = self.base_url
        return base.rstrip("/") + "/identity"


class MarketoApiClient:
    def __init__(self, base_url: str, client_id: str, client_secret: str):
        self.base_url = base_url.rstrip("/")
        self.token_manager = MarketoTokenManager(base_url, client_id, client_secret)

    def request(
        self,
        endpoint: str,
        method: str = "GET",
        params: Optional[Dict[str, Any]] = None,
        data: Optional[Dict[str, Any]] = None,
        content_type: str = "application/json",
    ) -> Any:
        if not endpoint.startswith("/"):
            endpoint = "/" + endpoint

        token = self.token_manager.get_token()
        headers = {"Authorization": f"Bearer {token}"}
        if content_type:
            headers["Content-Type"] = content_type

        request_kwargs: Dict[str, Any] = {"headers": headers, "timeout": 30}
        if params:
            request_kwargs["params"] = params

        if method.upper() in {"POST", "PUT", "PATCH"}:
            if content_type == "application/x-www-form-urlencoded":
                request_kwargs["data"] = data or {}
            else:
                request_kwargs["json"] = data or {}

        try:
            response = requests.request(method, f"{self.base_url}{endpoint}", **request_kwargs)
            response.raise_for_status()
        except RequestException as exc:
            raise MarketoApiError(
                "Marketo API request failed",
                status_code=getattr(exc.response, "status_code", None),
                response=getattr(exc.response, "text", None),
            ) from exc

        if not response.text:
            return {}

        try:
            return response.json()
        except ValueError:
            return response.text


def get_marketo_client_from_env() -> MarketoApiClient:
    base_url = os.getenv("MARKETO_BASE_URL")
    client_id = os.getenv("MARKETO_CLIENT_ID")
    client_secret = os.getenv("MARKETO_CLIENT_SECRET")

    if not base_url or not client_id or not client_secret:
        raise RuntimeError(
            "MARKETO_BASE_URL, MARKETO_CLIENT_ID, and MARKETO_CLIENT_SECRET environment variables are required to use Marketo tools"
        )

    return MarketoApiClient(base_url, client_id, client_secret)
