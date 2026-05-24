from fastapi.testclient import TestClient
from app.main import app

client = TestClient(app)


def test_model_compare_endpoint_works():
    response = client.get("/model/compare")
    assert response.status_code == 200
    data = response.json()
    assert "active_model" in data
    assert "runs" in data
