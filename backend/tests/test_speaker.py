import pytest
import numpy as np
from unittest.mock import patch, MagicMock
from app.schemas import CanonicalAudio, QualityMetrics, VadMetrics, SpectralFeatures, VerificationStatus
from app.speaker_auth import SpeakerAuthEngine

@pytest.fixture
def dummy_audio_good():
    return CanonicalAudio(
        session_id="test",
        pcm_data=np.random.randn(16000 * 3).astype(np.float32), # 3 seconds
        duration_ms=3000.0,
        quality=QualityMetrics(
            duration_seconds=3.0,
            sample_rate_hz=16000,
            channels=1,
            rms_energy=0.1,
            peak_amplitude=0.5,
            clipping_rate=0.0,
            snr_estimate_db=15.0,
            quality_pass=True
        ),
        vad=VadMetrics(
            speech_present=True,
            speech_ratio=0.8,
            silence_ratio=0.2
        ),
        spectral=SpectralFeatures(
            spectral_centroid=1000.0,
            spectral_rolloff=2000.0,
            zero_crossing_rate=0.05
        )
    )


@pytest.fixture
def dummy_audio_poor():
    return CanonicalAudio(
        session_id="test2",
        pcm_data=np.random.randn(16000 * 3).astype(np.float32) * 0.001,
        duration_ms=3000.0,
        quality=QualityMetrics(
            duration_seconds=3.0,
            sample_rate_hz=16000,
            channels=1,
            rms_energy=0.0001,
            peak_amplitude=0.001,
            clipping_rate=0.0,
            snr_estimate_db=2.0,
            quality_pass=False
        ),
        vad=VadMetrics(
            speech_present=False,
            speech_ratio=0.05,
            silence_ratio=0.95
        ),
        spectral=SpectralFeatures(
            spectral_centroid=500.0,
            spectral_rolloff=1000.0,
            zero_crossing_rate=0.01
        )
    )

@pytest.mark.asyncio
async def test_enrollment_consent(dummy_audio_good):
    engine = SpeakerAuthEngine(model_path="dummy.onnx")
    success, msg, profile = await engine.enroll_speaker(
        speaker_id="SPK-1",
        speaker_name="John Doe",
        canonical_audio=dummy_audio_good,
        consent_confirmed=False
    )
    assert not success
    assert "consent" in msg.lower()
    assert profile is None

@pytest.mark.asyncio
async def test_enrollment_quality(dummy_audio_poor):
    engine = SpeakerAuthEngine(model_path="dummy.onnx")
    success, msg, profile = await engine.enroll_speaker(
        speaker_id="SPK-1",
        speaker_name="John Doe",
        canonical_audio=dummy_audio_poor,
        consent_confirmed=True
    )
    assert not success
    assert "quality" in msg.lower() or "speech" in msg.lower()

@pytest.mark.asyncio
@patch('app.speaker_auth.SpeakerAuthEngine.extract_embedding')
async def test_enrollment_success(mock_extract, dummy_audio_good):
    # Mock embedding output (192-dim vector)
    mock_extract.return_value = np.ones(192, dtype=np.float32)

    engine = SpeakerAuthEngine(model_path="dummy.onnx")
    success, msg, profile = await engine.enroll_speaker(
        speaker_id="SPK-1",
        speaker_name="John Doe",
        canonical_audio=dummy_audio_good,
        consent_confirmed=True
    )
    
    assert success
    assert profile is not None
    assert profile.speaker_id == "SPK-1"
    assert profile.embedding_dimensions == 192
    assert profile.consent_confirmed is True

@pytest.mark.asyncio
@patch('app.speaker_auth.SpeakerAuthEngine.extract_embedding')
async def test_verify_no_profile(mock_extract, dummy_audio_good):
    mock_extract.return_value = np.ones(192, dtype=np.float32)
    engine = SpeakerAuthEngine(model_path="dummy.onnx")
    
    res = await engine.verify_speaker("UNKNOWN_SPK", dummy_audio_good)
    assert not res.enrolled_profile_available
    assert res.verification_status == VerificationStatus.no_profile

@pytest.mark.asyncio
@patch('app.speaker_auth.SpeakerAuthEngine.extract_embedding')
async def test_verify_match(mock_extract, dummy_audio_good):
    mock_extract.return_value = np.ones(192, dtype=np.float32)
    engine = SpeakerAuthEngine(model_path="dummy.onnx")
    
    await engine.enroll_speaker("SPK-1", "John", dummy_audio_good, True)
    
    res = await engine.verify_speaker("SPK-1", dummy_audio_good)
    assert res.enrolled_profile_available
    assert res.is_match
    assert res.verification_status == VerificationStatus.verified
    assert res.cosine_similarity > 0.99

@pytest.mark.asyncio
@patch('app.speaker_auth.SpeakerAuthEngine.extract_embedding')
async def test_verify_mismatch(mock_extract, dummy_audio_good):
    engine = SpeakerAuthEngine(model_path="dummy.onnx")
    
    # Enroll with one embedding
    mock_extract.return_value = np.ones(192, dtype=np.float32)
    await engine.enroll_speaker("SPK-1", "John", dummy_audio_good, True)
    
    # Verify with an orthogonal embedding
    mock_extract.return_value = np.zeros(192, dtype=np.float32)
    mock_extract.return_value[0] = 1.0 # orthogonal to ones if dim>1
    
    res = await engine.verify_speaker("SPK-1", dummy_audio_good)
    assert res.enrolled_profile_available
    assert not res.is_match
    assert res.verification_status == VerificationStatus.mismatch

@pytest.mark.asyncio
async def test_verify_poor_quality(dummy_audio_poor):
    engine = SpeakerAuthEngine(model_path="dummy.onnx")
    # Force add a profile directly to bypass enrollment checks for the test
    engine.profiles["SPK-1"] = MagicMock()
    
    res = await engine.verify_speaker("SPK-1", dummy_audio_poor)
    assert res.enrolled_profile_available
    assert res.verification_status == VerificationStatus.insufficient_quality
