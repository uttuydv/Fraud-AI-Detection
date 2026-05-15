"""Smoke tests for the API. Run after training:
    pytest -q
"""
import os
import pytest
from httpx import AsyncClient, ASGITransport

os.environ.setdefault("DATABASE_URL", "sqlite+aiosqlite:///./test_fraud.db")

from app.main import app  # noqa: E402


@pytest.mark.asyncio
async def test_root_and_health():
    async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as ac:
        r = await ac.get("/")
        assert r.status_code == 200
        h = await ac.get("/health")
        assert h.status_code == 200
        assert h.json()["status"] == "healthy"


@pytest.mark.asyncio
async def test_register_login_predict():
    async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as ac:
        # register
        r = await ac.post("/api/auth/register", json={
            "username": "demo", "email": "demo@example.com", "password": "demopass",
        })
        # may already exist on re-run
        if r.status_code == 400:
            r = await ac.post("/api/auth/login", json={"username": "demo", "password": "demopass"})
        assert r.status_code == 200
        token = r.json()["access_token"]
        h = {"Authorization": f"Bearer {token}"}

        # only test predict if models are loaded
        root = (await ac.get("/")).json()
        if not root.get("models_loaded"):
            pytest.skip("Models not trained yet.")

        payload = {
            "amount": 25000.0, "merchant_category": "online_shopping",
            "payment_method": "card_credit", "device_type": "web_desktop",
            "country": "RU", "hour": 2, "day_of_week": 5, "is_weekend": 1,
            "transaction_count_1h": 6, "transaction_count_24h": 18,
            "avg_amount_30d": 500.0, "amount_to_avg_ratio": 50.0,
            "distance_from_home_km": 4500.0, "time_since_last_tx_min": 2.0,
            "new_device": 1, "new_merchant": 1, "ip_risk_score": 0.9,
            "model": "xgboost",
        }
        r = await ac.post("/api/predict", json=payload, headers=h)
        assert r.status_code == 200
        body = r.json()
        assert "fraud_probability" in body
        assert body["risk_level"] in ("LOW", "MEDIUM", "HIGH", "CRITICAL")
