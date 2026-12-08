from fastapi.testclient import TestClient
from neuroroute.api import app

client = TestClient(app)

def test_preview_and_v2_are_available():
    request = {"prompt":"Design a distributed database architecture with security checks."}
    assert client.post("/v2/assess",json=request).status_code == 200
    report = client.post("/mission/preview",json=request).json()
    assert report["plan"]["assessment"]["complexity"] == "medium"
    assert report["plan"]["nodes"][-1]["component"] == "verifier"
    assert report["recommendation"]["request_id"] == report["plan"]["request_id"]
    assert "generation" not in report

def test_high_risk_stops_before_inference():
    report = client.post("/mission/execute",json={"prompt":"Delete this record."}).json()
    assert report["status"] == "approval_required"
    assert report["attempts"] == []
    assert report["generation"] is None
