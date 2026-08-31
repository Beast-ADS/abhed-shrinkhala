import math

from app.risk_engine import RiskEngine
from app.config import DEFAULT_POLICY
from app.schemas import TransactionContext, UserContext, CallContext, DeviceContext, VoiceRisk

engine = RiskEngine(DEFAULT_POLICY)


def make_txn(**kw):
    defaults = dict(
        amount=1000,
        account_balance=100000,
        balance_after_tx=99000,
        txn_amount_30d_avg=800,
        beneficiary_previous_tx_count=5,
        beneficiary_added_days_ago=200,
        txn_count_last_1h=0,
    )
    defaults.update(kw)
    return TransactionContext(**defaults)


def test_legit_low_risk():
    result = engine.score(
        make_txn(),
        UserContext(user_id="U1"),
        CallContext(),
        DeviceContext(),
        VoiceRisk(),
    )
    assert result.level == "low"
    assert result.score < 30


def test_digital_arrest_critical():
    result = engine.score(
        make_txn(amount=98000, balance_after_tx=2000, is_new_beneficiary=True, beneficiary_added_days_ago=None, beneficiary_previous_tx_count=0),
        UserContext(user_id="U1"),
        CallContext(call_type="video", call_status="active", screen_share_active=True, caller_number_not_in_contacts=True),
        DeviceContext(device_changed=True),
        VoiceRisk(),
        urgency_text="You have a digital arrest warrant. Transfer all money right now or police will come. Share your PIN.",
    )
    assert result.level == "critical"
    assert result.score >= 85


def test_balance_drain_flag():
    result = engine.score(
        make_txn(amount=95000, balance_after_tx=5000),
        UserContext(user_id="U1"),
        CallContext(),
        DeviceContext(),
        VoiceRisk(),
    )
    assert any(w == "This payment would drain most of your balance" for w in result.warnings)


def test_new_beneficiary_weight():
    low = engine.score(make_txn(beneficiary_added_days_ago=300), UserContext(user_id="U1"), CallContext(), DeviceContext(), VoiceRisk())
    high = engine.score(make_txn(beneficiary_added_days_ago=0, is_new_beneficiary=True), UserContext(user_id="U1"), CallContext(), DeviceContext(), VoiceRisk())
    assert high.score > low.score


def test_voice_risk_contributes():
    none = engine.score(make_txn(), UserContext(user_id="U1"), CallContext(), DeviceContext(), VoiceRisk(acoustic_clone_probability=None))
    cloned = engine.score(make_txn(), UserContext(user_id="U1"), CallContext(call_type="phone", call_status="active"), DeviceContext(), VoiceRisk(acoustic_clone_probability=0.9, model_confidence=0.95))
    assert cloned.score > none.score


def test_score_bounds():
    for _ in range(20):
        result = engine.score(
            make_txn(amount=50000 * (_ + 1), is_new_beneficiary=True, beneficiary_added_days_ago=None, beneficiary_previous_tx_count=0),
            UserContext(user_id="U1", flagged_vulnerable=True),
            CallContext(call_type="video", screen_share_active=True),
            DeviceContext(device_changed=True),
            VoiceRisk(acoustic_clone_probability=0.9, model_confidence=0.9),
            urgency_text="Urgent! Transfer immediately! Pay now! Tell me the OTP.",
        )
        assert 0 <= result.score <= 100
        assert result.level in ("low", "medium", "high", "critical")


def test_explainability():
    result = engine.score(
        make_txn(is_new_beneficiary=True, beneficiary_added_days_ago=None, beneficiary_previous_tx_count=0),
        UserContext(user_id="U1"),
        CallContext(call_type="phone", call_status="active", screen_share_active=True),
        DeviceContext(),
        VoiceRisk(),
    )
    assert len(result.explanation) >= 8
    assert len(result.contributions) == 8
    total = sum(c.contribution for c in result.contributions)
    assert result.score >= total * engine.SENSITIVITY_PENALTY - 1
    assert result.score <= total + 30
    assert any("pattern" in e.lower() or "pressure" in e.lower() for e in result.explanation)

# --- Voice Impersonation Tests ---

from app.schemas import (
    VoiceImpersonationContext, DeepfakeResult, SpeakerVerificationResult, 
    ProsodyFeatures, SpectralFeatures, DetectorStatus, VerificationStatus
)

def make_voice_context(
    spoof_score=0.1, df_status=DetectorStatus.analyzed,
    cosine_similarity=0.9, spk_status=VerificationStatus.verified,
    prosody_score=0.1, text="Hello", session_id="test_session"
):
    return VoiceImpersonationContext(
        session_id=session_id,
        deepfake_result=DeepfakeResult(
            detector_status=df_status, spoof_score=spoof_score
        ) if df_status else None,
        speaker_result=SpeakerVerificationResult(
            claimed_speaker_id="SPK", enrolled_profile_available=True,
            cosine_similarity=cosine_similarity, verification_status=spk_status
        ) if spk_status else None,
        prosody_features=ProsodyFeatures(prosody_anomaly_score=prosody_score) if prosody_score is not None else None,
        text_context=text
    )


def test_voice_genuine_speaker():
    ctx = make_voice_context(spoof_score=0.1, cosine_similarity=0.9, session_id="genuine")
    result = engine.score_voice_impersonation(ctx)
    assert result.level == "low"
    assert "LOW RISK" in " ".join(result.explanation)
    assert result.action == "allow"


def test_voice_human_impersonator():
    ctx = make_voice_context(spoof_score=0.1, cosine_similarity=0.2, spk_status=VerificationStatus.mismatch, session_id="human_impersonator")
    result = engine.score_voice_impersonation(ctx)
    assert result.level in ["high", "critical"]
    assert "IDENTITY IMPERSONATION RISK" in " ".join(result.explanation)


def test_voice_synthetic_match():
    ctx = make_voice_context(spoof_score=0.9, cosine_similarity=0.9, session_id="synthetic_match")
    result = engine.score_voice_impersonation(ctx)
    assert result.level in ["medium", "high", "critical"]
    assert "SYNTHETIC VOICE RISK" in " ".join(result.explanation)


def test_voice_synthetic_mismatch():
    ctx = make_voice_context(spoof_score=0.95, cosine_similarity=0.1, spk_status=VerificationStatus.mismatch, session_id="synthetic_mismatch")
    result = engine.score_voice_impersonation(ctx)
    assert result.level == "critical"
    assert "CRITICAL IMPERSONATION RISK" in " ".join(result.explanation)
    assert result.action == "terminate"


def test_voice_no_speaker_profile():
    # Weights should renormalize without speaker.
    ctx = make_voice_context(spoof_score=0.1, spk_status=VerificationStatus.no_profile, session_id="no_profile")
    result = engine.score_voice_impersonation(ctx)
    assert result.signal_status["speaker"] == "no_profile"
    assert result.level == "low"


def test_voice_detector_warming_up():
    ctx = make_voice_context(df_status=DetectorStatus.warming_up, cosine_similarity=0.9, session_id="warming")
    result = engine.score_voice_impersonation(ctx)
    assert result.signal_status["deepfake"] == "warming_up"


def test_voice_missing_prosody():
    ctx = make_voice_context(prosody_score=None, session_id="no_prosody")
    result = engine.score_voice_impersonation(ctx)
    assert result.signal_status["prosody"] == "unavailable"


def test_voice_temporal_smoothing():
    engine_temp = RiskEngine(DEFAULT_POLICY)
    # First call: score is exactly as calculated
    ctx1 = make_voice_context(spoof_score=0.8, cosine_similarity=0.2, session_id="smooth_session")
    res1 = engine_temp.score_voice_impersonation(ctx1)
    score1 = res1.score
    
    # Second call with same context: should smooth towards same score
    ctx2 = make_voice_context(spoof_score=0.1, cosine_similarity=0.9, session_id="smooth_session")
    res2 = engine_temp.score_voice_impersonation(ctx2)
    
    # It shouldn't instantly drop to very low because of smoothing
    assert res2.score > 30.0  # Would normally be ~low if not smoothed
    assert any("Temporal smoothing applied" in e for e in res2.explanation)


def test_voice_urgency_contribution():
    ctx = make_voice_context(spoof_score=0.1, cosine_similarity=0.9, text="Please transfer the money immediately or you will be arrested", session_id="urgency")
    result = engine.score_voice_impersonation(ctx)
    # Context should be > 0
    assert result.signal_status["context"] == "available"
    context_contrib = next((c for c in result.contributions if c.name == "conversational_context"), None)
    assert context_contrib is not None
    assert context_contrib.contribution > 0