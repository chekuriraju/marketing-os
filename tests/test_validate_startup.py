import os
from marketing_os.validate_startup import validate_envs


def test_validate_envs_missing(monkeypatch):
    # Ensure no SENDGRID_API_KEY is present
    monkeypatch.delenv('SENDGRID_API_KEY', raising=False)
    missing = validate_envs()
    assert 'SENDGRID_API_KEY' in missing


def test_validate_envs_present(monkeypatch):
    monkeypatch.setenv('SENDGRID_API_KEY', 'dummy')
    missing = validate_envs()
    assert missing == []
