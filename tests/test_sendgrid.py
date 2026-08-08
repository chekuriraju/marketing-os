from fastapi.testclient import TestClient
from marketing_os.server import app
from marketing_os.tools.sendgrid_email import (
    sendgrid_list_contacts,
    sendgrid_get_email_activity,
    sendgrid_get_stats,
    sendgrid_get_suppressions,
    sendgrid_send_email,
    sendgrid_get_events,
    sendgrid_get_events_by_email,
    sendgrid_get_event_stats,
    sendgrid_clear_events,
    get_event_manager,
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
    payload = [{"email": "test@example.com", "event": "open", "timestamp": 1234567890}]
    response = client.post("/sendgrid/webhook", json=payload)
    assert response.status_code == 200
    result = response.json()
    assert result["status"] == "accepted"
    assert result["received"] == 1
    assert result["processed"] == 1
    assert result["total_stored"] == 1


def test_sendgrid_webhook_invalid_payload():
    client = TestClient(app)
    # Clear any existing events first
    client.delete("/sendgrid/events")
    payload = {"email": "test@example.com", "event": "open"}  # Not a list
    response = client.post("/sendgrid/webhook", json=payload)
    # FastAPI returns 422 for validation errors when body doesn't match expected type
    assert response.status_code in [400, 422]


def test_sendgrid_webhook_multiple_events():
    client = TestClient(app)
    # Clear any existing events first
    client.delete("/sendgrid/events")
    payload = [
        {"email": "test1@example.com", "event": "open", "timestamp": 1234567890},
        {"email": "test2@example.com", "event": "click", "timestamp": 1234567891},
        {"email": "test3@example.com", "event": "bounce", "timestamp": 1234567892}
    ]
    response = client.post("/sendgrid/webhook", json=payload)
    assert response.status_code == 200
    result = response.json()
    assert result["received"] == 3
    assert result["processed"] == 3
    assert result["total_stored"] == 3


def test_sendgrid_webhook_invalid_event():
    client = TestClient(app)
    # Clear any existing events first
    client.delete("/sendgrid/events")
    payload = [{"email": "test@example.com", "event": "invalid_event", "timestamp": 1234567890}]
    response = client.post("/sendgrid/webhook", json=payload)
    assert response.status_code == 200
    result = response.json()
    assert result["received"] == 1
    assert result["processed"] == 0  # Invalid event should not be processed
    assert result["total_stored"] == 0


def test_sendgrid_get_events_empty():
    manager = get_event_manager()
    manager.clear_events()  # Ensure clean state
    result = sendgrid_get_events({})
    assert result["status"] == "success"
    assert result["count"] == 0
    assert result["events"] == []


def test_sendgrid_get_events_with_data():
    manager = get_event_manager()
    manager.clear_events()  # Ensure clean state
    
    # Add some test events
    test_events = [
        {"email": "test@example.com", "event": "open", "timestamp": 1234567890, "sg_event_id": "abc123"},
        {"email": "test@example.com", "event": "click", "timestamp": 1234567891, "sg_event_id": "def456"}
    ]
    manager.process_events(test_events)
    
    result = sendgrid_get_events({"limit": 10})
    assert result["status"] == "success"
    assert result["count"] == 2
    assert len(result["events"]) == 2


def test_sendgrid_get_events_by_type():
    manager = get_event_manager()
    manager.clear_events()  # Ensure clean state
    
    # Add test events of different types
    test_events = [
        {"email": "test@example.com", "event": "open", "timestamp": 1234567890},
        {"email": "test@example.com", "event": "click", "timestamp": 1234567891},
        {"email": "test@example.com", "event": "open", "timestamp": 1234567892}
    ]
    manager.process_events(test_events)
    
    result = sendgrid_get_events({"event_type": "open"})
    assert result["status"] == "success"
    assert result["count"] == 2
    
    result_click = sendgrid_get_events({"event_type": "click"})
    assert result_click["count"] == 1


def test_sendgrid_get_events_by_email():
    manager = get_event_manager()
    manager.clear_events()  # Ensure clean state
    
    # Add test events for different emails
    test_events = [
        {"email": "test1@example.com", "event": "open", "timestamp": 1234567890},
        {"email": "test2@example.com", "event": "open", "timestamp": 1234567891},
        {"email": "test1@example.com", "event": "click", "timestamp": 1234567892}
    ]
    manager.process_events(test_events)
    
    result = sendgrid_get_events_by_email({"email": "test1@example.com"})
    assert result["status"] == "success"
    assert result["count"] == 2
    assert result["email"] == "test1@example.com"


def test_sendgrid_get_event_stats():
    manager = get_event_manager()
    manager.clear_events()  # Ensure clean state
    
    # Add test events
    test_events = [
        {"email": "test@example.com", "event": "open", "timestamp": 1234567890},
        {"email": "test@example.com", "event": "click", "timestamp": 1234567891},
        {"email": "test@example.com", "event": "open", "timestamp": 1234567892}
    ]
    manager.process_events(test_events)
    
    result = sendgrid_get_event_stats({})
    assert result["status"] == "success"
    assert result["stats"]["total_events"] == 3
    assert result["stats"]["by_type"]["open"] == 2
    assert result["stats"]["by_type"]["click"] == 1


def test_sendgrid_clear_events():
    manager = get_event_manager()
    manager.clear_events()  # Ensure clean state
    
    # Add test events
    test_events = [
        {"email": "test@example.com", "event": "open", "timestamp": 1234567890},
        {"email": "test@example.com", "event": "click", "timestamp": 1234567891}
    ]
    manager.process_events(test_events)
    
    # Clear all events
    result = sendgrid_clear_events({})
    assert result["status"] == "success"
    assert result["cleared"] == 2
    
    # Verify events are cleared
    assert manager.get_event_count() == 0


def test_sendgrid_clear_events_by_type():
    manager = get_event_manager()
    manager.clear_events()  # Ensure clean state
    
    # Add test events
    test_events = [
        {"email": "test@example.com", "event": "open", "timestamp": 1234567890},
        {"email": "test@example.com", "event": "click", "timestamp": 1234567891},
        {"email": "test@example.com", "event": "open", "timestamp": 1234567892}
    ]
    manager.process_events(test_events)
    
    # Clear only open events
    result = sendgrid_clear_events({"event_type": "open"})
    assert result["status"] == "success"
    assert result["cleared"] == 2
    
    # Verify only click events remain
    assert manager.get_event_count() == 1
    remaining_events = manager.get_events()
    assert remaining_events[0]["event_type"] == "click"


def test_sendgrid_events_api_endpoints():
    client = TestClient(app)
    
    # Clear any existing events
    client.delete("/sendgrid/events")
    
    # Add events via webhook
    payload = [
        {"email": "test@example.com", "event": "open", "timestamp": 1234567890},
        {"email": "test@example.com", "event": "click", "timestamp": 1234567891}
    ]
    client.post("/sendgrid/webhook", json=payload)
    
    # Test GET /sendgrid/events
    response = client.get("/sendgrid/events")
    assert response.status_code == 200
    result = response.json()
    assert result["status"] == "success"
    assert result["count"] == 2
    
    # Test GET /sendgrid/events with event_type filter
    response = client.get("/sendgrid/events?event_type=open")
    assert response.status_code == 200
    result = response.json()
    assert result["count"] == 1
    
    # Test GET /sendgrid/events/email/{email}
    response = client.get("/sendgrid/events/email/test@example.com")
    assert response.status_code == 200
    result = response.json()
    assert result["count"] == 2
    assert result["email"] == "test@example.com"
    
    # Test GET /sendgrid/events/stats
    response = client.get("/sendgrid/events/stats")
    assert response.status_code == 200
    result = response.json()
    assert result["stats"]["total_events"] == 2
    
    # Test DELETE /sendgrid/events
    response = client.delete("/sendgrid/events")
    assert response.status_code == 200
    result = response.json()
    assert result["cleared"] == 2
