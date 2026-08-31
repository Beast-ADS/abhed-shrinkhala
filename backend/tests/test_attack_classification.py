import pytest
from app.schemas import VoiceImpersonationContext, DeepfakeResult, SpeakerVerificationResult, DetectorStatus, VerificationStatus, AttackType, ProsodyFeatures, SpectralFeatures
from app.risk_engine import RiskResult
from app.attack_classification import AttackClassifier

@pytest.fixture
def classifier():
    return AttackClassifier()

def make_ctx(text_context="", df_score=0.0, spk_sim=1.0, spk_status="verified"):
    df_res = DeepfakeResult(
        detector_status=DetectorStatus.analyzed,
        spoof_score=df_score,
        genuine_score=1.0 - df_score,
    )
    spk_res = SpeakerVerificationResult(
        claimed_speaker_id="user123",
        enrolled_profile_available=True,
        cosine_similarity=spk_sim,
        verification_status=VerificationStatus(spk_status),
        is_match=spk_sim >= 0.65,
        inference_latency_ms=10.0
    )
    return VoiceImpersonationContext(
        session_id="test_session",
        deepfake_result=df_res,
        speaker_result=spk_res,
        text_context=text_context
    )

def test_genuine_call(classifier):
    ctx = make_ctx("Hello, how are you?", df_score=0.1, spk_sim=0.9, spk_status="verified")
    risk = RiskResult(score=10.0, level="low")
    res = classifier.classify(ctx, risk)
    
    assert res.primary_attack_type == AttackType.GENUINE_CALL
    assert not res.secondary_indicators

def test_voice_cloning_only(classifier):
    ctx = make_ctx("Hello, I am speaking normally.", df_score=0.8, spk_sim=0.9, spk_status="verified")
    risk = RiskResult(score=60.0, level="high")
    res = classifier.classify(ctx, risk)
    
    assert res.primary_attack_type == AttackType.VOICE_CLONING
    assert "VOICE_CLONING_DETECTED" in res.secondary_indicators

def test_human_impersonation(classifier):
    ctx = make_ctx("Hi this is me.", df_score=0.1, spk_sim=0.2, spk_status="mismatch")
    risk = RiskResult(score=50.0, level="medium")
    res = classifier.classify(ctx, risk)
    
    assert res.primary_attack_type == AttackType.HUMAN_IMPERSONATION
    assert "VOICE_CLONING_DETECTED" not in res.secondary_indicators

def test_bank_officer_otp(classifier):
    ctx = make_ctx("This is your bank manager. Share your OTP right now.", df_score=0.1, spk_sim=0.1, spk_status="mismatch")
    risk = RiskResult(score=80.0, level="high")
    res = classifier.classify(ctx, risk)
    
    ctx = make_ctx("This is RBI. Share your OTP.", df_score=0.1, spk_sim=0.1, spk_status="mismatch")
    res = classifier.classify(ctx, risk)
    
    assert res.primary_attack_type == AttackType.BANK_OFFICER_IMPERSONATION
    assert "OTP_CREDENTIAL_REQUEST" in res.secondary_indicators

def test_executive_transfer(classifier):
    ctx = make_ctx("This is the police. Transfer money to this account.", df_score=0.1, spk_sim=0.1, spk_status="mismatch")
    risk = RiskResult(score=80.0, level="high")
    res = classifier.classify(ctx, risk)
    
    assert res.primary_attack_type == AttackType.EXECUTIVE_IMPERSONATION

def test_digital_arrest(classifier):
    ctx = make_ctx("Police warrant. You will be arrested. Transfer the money.", df_score=0.1, spk_sim=0.1, spk_status="mismatch")
    risk = RiskResult(score=95.0, level="critical")
    res = classifier.classify(ctx, risk)
    
    assert res.primary_attack_type == AttackType.DIGITAL_ARREST

def test_family_emergency(classifier):
    ctx = make_ctx("Your son is in the hospital. Send money right now.", df_score=0.1, spk_sim=0.1, spk_status="mismatch")
    risk = RiskResult(score=75.0, level="high")
    res = classifier.classify(ctx, risk)
    
    assert res.primary_attack_type == AttackType.FAMILY_EMERGENCY

def test_generic_otp(classifier):
    ctx = make_ctx("Please share the OTP sent to your phone.", df_score=0.1, spk_sim=0.1, spk_status="mismatch")
    risk = RiskResult(score=60.0, level="high")
    res = classifier.classify(ctx, risk)
    
    assert res.primary_attack_type == AttackType.OTP_CREDENTIAL_SCAM
    assert "OTP_CREDENTIAL_REQUEST" in res.secondary_indicators

def test_clone_social_engineering(classifier):
    ctx = make_ctx("I am stuck, transfer money right now.", df_score=0.9, spk_sim=0.9, spk_status="verified")
    risk = RiskResult(score=85.0, level="critical")
    res = classifier.classify(ctx, risk)
    
    assert res.primary_attack_type == AttackType.VOICE_CLONE_SOCIAL_ENGINEERING
    assert "VOICE_CLONING_DETECTED" in res.secondary_indicators
    assert "HIGH_URGENCY" in res.secondary_indicators

def test_unknown_suspicious(classifier):
    ctx = make_ctx("Hello.", df_score=0.1, spk_sim=0.8, spk_status="verified")
    risk = RiskResult(score=65.0, level="high")
    res = classifier.classify(ctx, risk)
    
    assert res.primary_attack_type == AttackType.UNKNOWN_SUSPICIOUS

def test_missing_transcript(classifier):
    ctx = make_ctx("", df_score=0.85, spk_sim=0.8, spk_status="verified")
    risk = RiskResult(score=75.0, level="high")
    res = classifier.classify(ctx, risk)
    
    assert res.primary_attack_type == AttackType.VOICE_CLONING
    assert "VOICE_CLONING_DETECTED" in res.secondary_indicators
