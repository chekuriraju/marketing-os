from fastapi.testclient import TestClient
from marketing_os.server import app
from marketing_os.tools.sendgrid_email import (
    sendgrid_list_contacts,
    sendgrid_get_email_activity,
    sendgrid_get_stats,
    sendgrid_get_suppressions,
    sendgrid_send_email,
)


def test_sendgrid_send_email_missing_key(monkeypatch):
    monkeypatch.delenv("SENDGRID_API_KEY", raising=False)
    result = sendgrid_send_email({
        "to": "test@example.com",
        "from": "sender@example.com",
        "subject": "Test",
        "html": "<h1>Test</h1>"
    })
    assert result["status"] == "error"


def test_sendgrid_send_email_uses_runtime_api_key(monkeypatch):
    monkeypatch.setenv("SENDGRID_API_KEY", "test-api-key")

    class DummyResponse:
        status_code = 202
        text = "Accepted"
        headers = {}

        def raise_for_status(self):
            return None

    def fake_request(method, url, params=None, json=None, data=None, headers=None, timeout=None):
        assert method == "POST"
        assert url == "https://api.sendgrid.com/v3/mail/send"
        assert headers["Authorization"] == "Bearer test-api-key"
        assert headers["Content-Type"] == "application/json"
        assert json["personalizations"][0]["to"][0]["email"] == "test@example.com"
        assert json["from"]["email"] == "sender@example.com"
        return DummyResponse()

    monkeypatch.setattr("marketing_os.tools.sendgrid_email.requests.request", fake_request)
    result = sendgrid_send_email({
        "to": "test@example.com",
        "from": "sender@example.com",
        "subject": "Test",
        "html": "<h1>Test</h1>"
    })

    assert result["status"] == "success"


def test_sendgrid_get_email_activity(monkeypatch):
    monkeypatch.setenv("SENDGRID_API_KEY", "test-api-key")

    class DummyResponse:
        status_code = 200
        headers = {"Content-Type": "application/json"}
        text = '{"messages": []}'

        def raise_for_status(self):
            return None

        def json(self):
            return {"messages": []}

    def fake_request(method, url, params=None, json=None, data=None, headers=None, timeout=None):
        assert method == "GET"
        assert url == "https://api.sendgrid.com/v3/messages"
        assert params["query"] == "email=example@example.com"
        assert params["limit"] == 10
        return DummyResponse()

    monkeypatch.setattr("marketing_os.tools.sendgrid_email.requests.request", fake_request)
    response = sendgrid_get_email_activity({"query": "email=example@example.com", "limit": 10})
    assert response == {"messages": []}


def test_sendgrid_get_stats(monkeypatch):
    monkeypatch.setenv("SENDGRID_API_KEY", "test-api-key")

    class DummyResponse:
        status_code = 200
        headers = {"Content-Type": "application/json"}
        text = '{"stats": []}'

        def raise_for_status(self):
            return None

        def json(self):
            return {"stats": []}

    def fake_request(method, url, params=None, json=None, data=None, headers=None, timeout=None):
        assert method == "GET"
        assert url == "https://api.sendgrid.com/v3/stats"
        assert params["start_date"] == "2026-01-01"
        assert params["aggregated_by"] == "day"
        return DummyResponse()

    monkeypatch.setattr("marketing_os.tools.sendgrid_email.requests.request", fake_request)
    response = sendgrid_get_stats({"start_date": "2026-01-01", "aggregated_by": "day"})
    assert response == {"stats": []}


def test_sendgrid_get_suppressions(monkeypatch):
    monkeypatch.setenv("SENDGRID_API_KEY", "test-api-key")

    class DummyResponse:
        status_code = 200
        headers = {"Content-Type": "application/json"}
        text = '{"result": []}'

        def raise_for_status(self):
            return None

        def json(self):
            return {"result": []}

    def fake_request(method, url, params=None, json=None, data=None, headers=None, timeout=None):
        assert method == "GET"
        assert url == "https://api.sendgrid.com/v3/suppression/bounces"
        assert params["email"] == "test@example.com"
        return DummyResponse()

    monkeypatch.setattr("marketing_os.tools.sendgrid_email.requests.request", fake_request)
    response = sendgrid_get_suppressions({"suppressionType": "bounces", "email": "test@example.com"})
    assert response == {"result": []}


def test_sendgrid_list_contacts(monkeypatch):
    monkeypatch.setenv("SENDGRID_API_KEY", "test-api-key")

    class DummyResponse:
        status_code = 200
        headers = {"Content-Type": "application/json"}
        text = '{"result": []}'

        def raise_for_status(self):
            return None

        def json(self):
            return {"result": []}

    def fake_request(method, url, params=None, json=None, data=None, headers=None, timeout=None):
        assert method == "GET"
        assert url == "https://api.sendgrid.com/v3/marketing/contacts"
        assert params["query"] == "email=example@example.com"
        return DummyResponse()

    monkeypatch.setattr("marketing_os.tools.sendgrid_email.requests.request", fake_request)
    response = sendgrid_list_contacts({"query": "email=example@example.com"})
    assert response == {"result": []}


def test_sendgrid_webhook_endpoint():
    client = TestClient(app)
    payload = [{"email": "test@example.com", "event": "open"}]
    response = client.post("/sendgrid/webhook", json=payload)
    assert response.status_code == 200
    assert response.json() == {"status": "accepted", "received": 1}
