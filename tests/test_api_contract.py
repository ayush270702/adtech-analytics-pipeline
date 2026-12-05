from fastapi.testclient import TestClient
from src.api.main import app
client = TestClient(app)

def test_health_endpoint_has_contract():
    response = client.get("/health")
    assert response.status_code in (200, 503)
    assert "status" in response.json()

def test_ads_endpoint_requires_valid_pagination():
    response = client.get("/api/v1/ads?page=0")
    assert response.status_code == 422

def test_performance_rejects_invalid_date_range():
    response = client.get("/api/v1/ad-performance?start_date=2026-11-10&end_date=2026-11-01")
    assert response.status_code in (400, 503)
