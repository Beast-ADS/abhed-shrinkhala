import pytest
import os
from pathlib import Path
from fastapi.testclient import TestClient
from app.main import app
from app.demo_manifest import (
    get_demo_cases_manifest,
    get_demo_case_by_id,
    resolve_trusted_audio_path,
    validate_demo_asset,
    DEMO_CASES
)

@pytest.fixture
def client():
    return TestClient(app)

def test_demo_cases_discovery():
    """Verify that all 10 configured demo cases are discovered."""
    cases = get_demo_cases_manifest()
    assert len(cases) == 10
    case_ids = {c["case_id"] for c in cases}
    assert "demo-genuine-01" in case_ids
    assert "demo-human-impersonation-01" in case_ids
    assert "demo-voice-cloning-01" in case_ids

def test_valid_genuine_asset_status():
    """Verify that demo-genuine-01 is discovered as available with valid audio properties."""
    case = get_demo_case_by_id("demo-genuine-01")
    assert case is not None
    assert case["asset_status"] == "available"
    assert case["audio_properties"] is not None
    assert case["audio_properties"]["duration_sec"] >= 1.0
    assert case["audio_properties"]["sample_rate_hz"] == 16000
    assert case["audio_properties"]["channels"] == 1

def test_missing_asset_status():
    """Verify that scenarios without audio files are accurately flagged as missing."""
    case = get_demo_case_by_id("demo-bank-officer-01")
    assert case is not None
    assert case["asset_status"] == "missing"
    assert case["audio_properties"] is None
    assert "recording_spec" in case

def test_path_traversal_rejection():
    """Ensure path traversal attacks are rejected and return None."""
    traversal_path = "../../secrets/passwords.txt"
    resolved = resolve_trusted_audio_path(traversal_path)
    assert resolved is None

def test_invalid_case_not_found(client):
    """Test 404 response on non-existent demo case."""
    res = client.get("/api/demo/cases/non-existent-case-999")
    assert res.status_code == 404

def test_analyze_missing_case_returns_400(client):
    """Test that analyzing a missing asset returns HTTP 400."""
    res = client.post("/api/demo/cases/demo-bank-officer-01/analyze")
    assert res.status_code == 400
    assert "missing" in res.json()["detail"]

def test_analyze_available_genuine_case(client):
    """Test end-to-end real pipeline analysis on available genuine demo case."""
    res = client.post("/api/demo/cases/demo-genuine-01/analyze")
    assert res.status_code == 200
    data = res.json()
    assert "risk" in data
    assert "deepfake" in data
    assert "speaker" in data
    assert data["risk"]["level"] == "low"
    assert data["deepfake"]["spoof_score"] < 0.05
    assert data["risk"]["attack_classification"]["primary_attack_type"] == "GENUINE_CALL"
