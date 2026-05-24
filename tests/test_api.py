from fastapi.testclient import TestClient
from app.main import app

client = TestClient(app)


def test_health():
    response = client.get("/health")
    assert response.status_code == 200
    assert response.json()["status"] == "ok"


def test_categorize_endpoint():
    response = client.post(
        "/sms/categorize",
        json={"sender": "JK-SmplPL", "text": "Rs.95.15 on Zomato charged via Simpl."},
    )
    assert response.status_code == 200
    data = response.json()
    assert data["is_transaction"] is True
    assert data["category"] == "Food & Drinks"
    assert "latency_ms" in data
