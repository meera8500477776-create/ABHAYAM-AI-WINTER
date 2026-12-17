from fastapi.testclient import TestClient
from services.api.main import app

client = TestClient(app)

def test_health_is_explicitly_scaffold():
    response = client.get("/api/health")
    assert response.status_code == 200
    assert response.json() == {"status": "ok", "mode": "architecture_scaffold"}

def test_status_never_claims_unconfigured_cloud_or_ai():
    response = client.get("/api/v1/status")
    assert response.status_code == 200
    payload = response.json()
    assert payload["ai_connected"] is False
    assert payload["cloud_connected"] is False
    assert [c["id"] for c in payload["capabilities"]] == ["F01", "F02", "F03", "F04", "F05"]
    assert payload["capabilities"][3]["state"] == "planned"

def test_no_cross_origin_cors_headers_enabled_by_default():
    response = client.get("/api/v1/status", headers={"Origin": "https://unknown.example"})
    assert "access-control-allow-origin" not in response.headers
