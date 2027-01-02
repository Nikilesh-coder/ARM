"""Exercise ARM's real Supabase authentication boundary without touching live accounts."""
from types import SimpleNamespace
from unittest.mock import Mock

import pytest
from fastapi.testclient import TestClient
from apps.api.main import app
from apps.api.core.config import settings
from apps.api.core.database import db_manager

client = TestClient(app)


@pytest.fixture
def provider(monkeypatch):
    auth = Mock()
    auth.get_user.return_value = SimpleNamespace(user=SimpleNamespace(
        id="00000000-0000-4000-8000-000000000011", email="a@example.invalid", user_metadata={}))
    monkeypatch.setattr(settings, "environment", "production")
    monkeypatch.setattr(db_manager, "_supabase_client", SimpleNamespace(auth=auth))
    return auth


def test_no_account_enumeration(provider):
    for email in ("a@example.invalid", "missing@example.invalid"):
        assert client.get("/api/v1/auth/user-status", params={"email": email}).status_code == 404
    assert not provider.mock_calls


def test_repeated_authenticated_access_does_not_send_mail(provider):
    for _ in range(3):
        response = client.get("/api/v1/projects", headers={"Authorization": "Bearer test-session"})
        assert response.status_code == 200
    assert provider.get_user.call_count == 3
    assert all(call[0] == "get_user" for call in provider.mock_calls)


def test_signup_cannot_be_triggered_by_anonymous_workspace_request(provider):
    assert client.get("/api/v1/projects").status_code == 401
    assert client.post("/api/v1/auth/signup", json={"email": "a@example.invalid"}).status_code == 404
    assert not provider.mock_calls


def test_provider_rate_limit_fails_closed_without_retries_or_recovery_email(provider):
    provider.get_user.side_effect = RuntimeError("429 over_email_send_rate_limit")
    response = client.get("/api/v1/projects", headers={"Authorization": "Bearer revoked"})
    assert response.status_code == 401
    assert "over_email" not in response.text
    provider.get_user.assert_called_once_with("revoked")
    provider.reset_password_email.assert_not_called()
