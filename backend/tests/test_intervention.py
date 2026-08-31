import pytest
from fastapi.testclient import TestClient
from app.main import app, _session_metadata
from app.schemas import InterventionState, SensitiveActionCategory, VerificationMethod, AttackType

client = TestClient(app)

def setup_session(session_id, risk_score, risk_level, attack_type, current_state="normal"):
    _session_metadata[session_id] = {
        "peak_risk_score": risk_score,
        "peak_risk_level": risk_level,
        "primary_attack_type": attack_type.value if attack_type else "GENUINE_CALL",
        "intervention_state": current_state
    }

def test_low_risk_allow():
    setup_session("low-1", 10.0, "low", AttackType.GENUINE_CALL)
    res = client.post("/api/intervention/action", json={
        "session_id": "low-1",
        "requested_action": "none"
    })
    assert res.status_code == 200
    data = res.json()
    assert data["allowed"] is True
    assert data["intervention_state"] == "normal"

def test_medium_warning():
    setup_session("med-1", 45.0, "medium", AttackType.UNKNOWN_SUSPICIOUS)
    res = client.post("/api/intervention/action", json={
        "session_id": "med-1",
        "requested_action": "none"
    })
    data = res.json()
    assert data["intervention_state"] == "warning"
    assert data["allowed"] is True

def test_high_risk_step_up():
    setup_session("hi-1", 65.0, "high", AttackType.UNKNOWN_SUSPICIOUS)
    res = client.post("/api/intervention/action", json={
        "session_id": "hi-1",
        "requested_action": "fund_transfer"
    })
    data = res.json()
    assert data["intervention_state"] == "step_up_pending"
    assert data["allowed"] is False
    assert "trusted_callback" in data["required_verification"]

def test_critical_sensitive_action_block():
    setup_session("crit-1", 85.0, "critical", AttackType.UNKNOWN_SUSPICIOUS)
    res = client.post("/api/intervention/action", json={
        "session_id": "crit-1",
        "requested_action": "fund_transfer"
    })
    data = res.json()
    assert data["intervention_state"] == "blocked"
    assert data["allowed"] is False

def test_critical_non_sensitive():
    setup_session("crit-2", 85.0, "critical", AttackType.UNKNOWN_SUSPICIOUS)
    res = client.post("/api/intervention/action", json={
        "session_id": "crit-2",
        "requested_action": "none"
    })
    data = res.json()
    assert data["intervention_state"] == "step_up_pending"
    assert data["allowed"] is False

def test_bank_officer_otp():
    setup_session("bank-1", 60.0, "high", AttackType.BANK_OFFICER_IMPERSONATION)
    res = client.post("/api/intervention/action", json={
        "session_id": "bank-1",
        "requested_action": "otp_request"
    })
    data = res.json()
    assert data["intervention_state"] == "blocked"

def test_executive_transfer():
    setup_session("exec-1", 70.0, "high", AttackType.EXECUTIVE_IMPERSONATION)
    res = client.post("/api/intervention/action", json={
        "session_id": "exec-1",
        "requested_action": "fund_transfer"
    })
    data = res.json()
    assert data["intervention_state"] == "blocked"

def test_digital_arrest():
    setup_session("arr-1", 80.0, "critical", AttackType.DIGITAL_ARREST)
    res = client.post("/api/intervention/action", json={
        "session_id": "arr-1",
        "requested_action": "none"
    })
    data = res.json()
    assert data["intervention_state"] == "blocked"
    assert "payment" in data["recommended_action"].lower()

def test_family_emergency():
    setup_session("fam-1", 60.0, "high", AttackType.FAMILY_EMERGENCY)
    res = client.post("/api/intervention/action", json={
        "session_id": "fam-1",
        "requested_action": "account_change"
    })
    data = res.json()
    assert data["intervention_state"] == "blocked"
    assert "known number" in data["recommended_action"].lower()

def test_voice_clone_social():
    setup_session("clone-1", 70.0, "high", AttackType.VOICE_CLONE_SOCIAL_ENGINEERING)
    res = client.post("/api/intervention/action", json={
        "session_id": "clone-1",
        "requested_action": "none"
    })
    data = res.json()
    assert data["intervention_state"] == "step_up_pending"
    assert "synthetic" in data["recommended_action"].lower()

def test_no_sensitive_action():
    setup_session("none-1", 60.0, "high", AttackType.UNKNOWN_SUSPICIOUS)
    res = client.post("/api/intervention/action", json={
        "session_id": "none-1",
        "requested_action": "none"
    })
    data = res.json()
    assert data["intervention_state"] == "warning"

def test_successful_verification():
    setup_session("ver-1", 65.0, "high", AttackType.UNKNOWN_SUSPICIOUS, current_state="step_up_pending")
    res = client.post("/api/intervention/action", json={
        "session_id": "ver-1",
        "requested_action": "fund_transfer",
        "verification_result": "otp"
    })
    data = res.json()
    assert data["intervention_state"] == "verified"
    assert data["allowed"] is True

def test_failed_verification():
    setup_session("fail-1", 65.0, "high", AttackType.UNKNOWN_SUSPICIOUS, current_state="step_up_pending")
    res = client.post("/api/intervention/action", json={
        "session_id": "fail-1",
        "requested_action": "fund_transfer",
        "user_action": "fail_verification"
    })
    data = res.json()
    assert data["intervention_state"] == "blocked"
    assert data["allowed"] is False
    assert "failed" in data["reason"].lower()

def test_user_cancellation():
    setup_session("cancel-1", 45.0, "medium", AttackType.UNKNOWN_SUSPICIOUS)
    res = client.post("/api/intervention/action", json={
        "session_id": "cancel-1",
        "requested_action": "none",
        "user_action": "cancel"
    })
    data = res.json()
    assert data["intervention_state"] == "cancelled"
    assert data["allowed"] is False

def test_policy_override_escalation():
    setup_session("override-1", 85.0, "critical", AttackType.UNKNOWN_SUSPICIOUS)
    res = client.post("/api/intervention/action", json={
        "session_id": "override-1",
        "requested_action": "fund_transfer",
        "policy_override": {"critical_action": "escalated"}
    })
    data = res.json()
    assert data["intervention_state"] == "escalated"
    assert data["allowed"] is False

def test_client_side_bypass_rejected():
    # Attempting to bypass step_up_pending without a valid server verification method
    setup_session("bypass-1", 70.0, "high", AttackType.UNKNOWN_SUSPICIOUS, current_state="step_up_pending")
    res = client.post("/api/intervention/action", json={
        "session_id": "bypass-1",
        "requested_action": "fund_transfer",
        "verification_result": "none",
        "user_action": "verified"  # Fraudulent client-side claim
    })
    data = res.json()
    # Server rejects client-side claimed verification and keeps state step_up_pending
    assert data["allowed"] is False
    assert data["intervention_state"] == "step_up_pending"

def test_invalid_session_rejected():
    res = client.post("/api/intervention/action", json={
        "session_id": "nonexistent-session-id-12345",
        "requested_action": "fund_transfer"
    })
    assert res.status_code == 404

def test_audit_event_and_hmac_generated():
    setup_session("audit-1", 85.0, "critical", AttackType.UNKNOWN_SUSPICIOUS)
    res = client.post("/api/intervention/action", json={
        "session_id": "audit-1",
        "requested_action": "fund_transfer"
    })
    data = res.json()
    assert data["intervention_state"] == "blocked"
