"""Smoke tests for MindAnchor API endpoints."""
import os
import pytest
from unittest.mock import patch, MagicMock, AsyncMock

os.environ.setdefault("OPENAI_API_KEY", "test")
os.environ.setdefault("SUPABASE_URL", "https://test.supabase.co")
os.environ.setdefault("SUPABASE_SERVICE_ROLE_KEY", "test-key")
os.environ.setdefault("AUTH_JWT_SECRET", "testsecret123456789012345678901234567890")
os.environ.setdefault("RESEND_API_KEY", "re_test")
os.environ.setdefault("AUTH_EMAIL_FROM", "Test <test@test.com>")

from fastapi.testclient import TestClient


@pytest.fixture
def client():
    with patch("shared.db.client.get_supabase") as mock_sb:
        mock_sb.return_value = MagicMock()
        from gateway.main import app
        yield TestClient(app)


def test_health(client):
    res = client.get("/api/health")
    assert res.status_code == 200
    assert res.json() == {"status": "ok"}


def test_login_missing_fields(client):
    res = client.post("/api/auth/login", json={})
    assert res.status_code == 422


def test_signup_missing_fields(client):
    res = client.post("/api/auth/signup", json={})
    assert res.status_code == 422


def test_signup_short_password(client):
    res = client.post("/api/auth/signup", json={"email": "a@b.com", "password": "short"})
    assert res.status_code == 422


def test_sessions_requires_auth(client):
    res = client.get("/api/sessions")
    assert res.status_code in (401, 403)


def test_dashboard_requires_auth(client):
    res = client.get("/api/sessions/00000000-0000-0000-0000-000000000000/dashboard")
    assert res.status_code in (401, 403)


def test_chat_requires_auth(client):
    res = client.post(
        "/api/sessions/00000000-0000-0000-0000-000000000000/chat",
        json={"message": "hello"},
    )
    assert res.status_code in (401, 403)


def test_todos_requires_auth(client):
    res = client.get("/api/sessions/00000000-0000-0000-0000-000000000000/todos")
    assert res.status_code in (401, 403)


def test_checkin_requires_auth(client):
    res = client.post(
        "/api/sessions/00000000-0000-0000-0000-000000000000/checkin",
        json={"mood_score": 3, "stress_level": 3, "sleep_hours": 7},
    )
    assert res.status_code in (401, 403)


def test_login_no_account(client):
    with patch("shared.db.repositories.UserRepository.get_by_email", return_value=None):
        res = client.post("/api/auth/login", json={"email": "nobody@test.com", "password": "password123"})
        assert res.status_code in (401, 404)


def test_verify_otp_bad_token(client):
    res = client.post("/api/auth/verify-otp", json={"email": "a@b.com", "token": "000000", "purpose": "signup"})
    assert res.status_code in (400, 401, 404)
