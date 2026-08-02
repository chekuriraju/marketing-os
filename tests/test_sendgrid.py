from marketing_os.tools.sendgrid_email import sendgrid_send_email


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

    def fake_post(url, json, headers):
        assert url == "https://api.sendgrid.com/v3/mail/send"
        assert headers["Authorization"] == "Bearer test-api-key"
        assert headers["Content-Type"] == "application/json"
        assert json["personalizations"][0]["to"][0]["email"] == "test@example.com"
        assert json["from"]["email"] == "sender@example.com"
        return DummyResponse()

    monkeypatch.setattr("marketing_os.tools.sendgrid_email.requests.post", fake_post)
    result = sendgrid_send_email({
        "to": "test@example.com",
        "from": "sender@example.com",
        "subject": "Test",
        "html": "<h1>Test</h1>"
    })

    assert result["status"] == "success"