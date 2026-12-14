from __future__ import annotations

from fastapi.testclient import TestClient

import app.api.service as service_module
from app.api.main import app
from app.config import reset_settings_cache


def _client(tmp_path, monkeypatch):
    monkeypatch.setenv("API_KEYS", "a-key:stu_maya_chen")
    monkeypatch.setenv("SQLITE_PATH", str(tmp_path / "ledger.db"))
    reset_settings_cache()
    service_module._service = None
    app.middleware_stack = None
    return TestClient(app)


def test_memory_cost_days_above_the_limit_returns_422(tmp_path, monkeypatch):
    with _client(tmp_path, monkeypatch) as client:
        response = client.get(
            "/api/ledger/memory-costs",
            params={"days": 366},
            headers={"X-API-Key": "a-key"},
        )
    assert response.status_code == 422


def test_an_overlong_session_id_returns_422(tmp_path, monkeypatch):
    with _client(tmp_path, monkeypatch) as client:
        response = client.post(
            "/api/chat",
            headers={"X-API-Key": "a-key"},
            json={
                "user_id": "stu_maya_chen",
                "session_id": "s" * 129,
                "message": "help with moles",
                "mode": "tiered",
            },
        )
    assert response.status_code == 422
