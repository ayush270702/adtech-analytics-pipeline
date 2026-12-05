from fastapi.testclient import TestClient
from src.api.main import app
client=TestClient(app)
def test_health_contract():
 response=client.get('/health');assert response.status_code in (200,503)
