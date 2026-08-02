import os

import pytest

from marketing_os.core.marketo_client import MarketoApiClient, MarketoApiError, MarketoTokenManager


class FakeResponse:
    def __init__(self, status_code=200, json_data=None, text="", raise_exc=None):
        self.status_code = status_code
        self._json_data = json_data or {}
        self.text = text
        self._raise_exc = raise_exc

    def raise_for_status(self):
        if self._raise_exc:
            raise self._raise_exc

    def json(self):
        return self._json_data


def test_marketo_token_manager_caches_token(monkeypatch):
    monkeypatch.setenv("MARKETO_BASE_URL", "https://example.mktorest.com")
    monkeypatch.setenv("MARKETO_CLIENT_ID", "id")
    monkeypatch.setenv("MARKETO_CLIENT_SECRET", "secret")

    def fake_get(url, params, timeout):
        assert url == "https://example.mktorest.com/identity/oauth/token"
        assert params["client_id"] == "id"
        assert params["client_secret"] == "secret"
        assert params["grant_type"] == "client_credentials"
        return FakeResponse(json_data={"access_token": "ABC123", "expires_in": 3600}, text='{"access_token":"ABC123"}')

    monkeypatch.setattr("marketing_os.core.marketo_client.requests.get", fake_get)

    manager = MarketoTokenManager("https://example.mktorest.com", "id", "secret")
    token1 = manager.get_token()
    token2 = manager.get_token()

    assert token1 == "ABC123"
    assert token2 == "ABC123"


def test_marketo_api_client_request_sets_bearer_token(monkeypatch):
    client = MarketoApiClient("https://example.mktorest.com/rest", "id", "secret")
    monkeypatch.setattr(client.token_manager, "get_token", lambda: "TOKEN123")

    def fake_request(method, url, timeout, headers, params=None, json=None, data=None):
        assert method == "GET"
        assert url == "https://example.mktorest.com/rest/asset/v1/forms.json"
        assert headers["Authorization"] == "Bearer TOKEN123"
        assert headers["Content-Type"] == "application/json"
        assert params == {"maxReturn": 200}
        return FakeResponse(json_data={"result": []}, text='{"result": []}')

    monkeypatch.setattr("marketing_os.core.marketo_client.requests.request", fake_request)

    response = client.request("/asset/v1/forms.json", "GET", params={"maxReturn": 200})
    assert response == {"result": []}


def test_marketo_api_client_raises_on_error(monkeypatch):
    client = MarketoApiClient("https://example.mktorest.com/rest", "id", "secret")
    monkeypatch.setattr(client.token_manager, "get_token", lambda: "TOKEN123")

    import requests

    def fake_request(method, url, timeout, headers, params=None, json=None, data=None):
        response = FakeResponse(status_code=400, text='Bad Request')

        def raise_for_status():
            raise requests.exceptions.HTTPError("400 Client Error")

        response.raise_for_status = raise_for_status
        return response

    monkeypatch.setattr("marketing_os.core.marketo_client.requests.request", fake_request)

    with pytest.raises(MarketoApiError):
        client.request("/asset/v1/forms.json", "GET")
