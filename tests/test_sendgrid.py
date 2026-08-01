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
