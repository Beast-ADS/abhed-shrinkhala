import pytest
import numpy as np
from app.schemas import CanonicalAudio, QualityMetrics, VadMetrics, SpectralFeatures
from app.asr_service import asr_service

def _mock_audio(duration_ms: int) -> CanonicalAudio:
    return CanonicalAudio(
        pcm_data=np.zeros(int(16 * duration_ms), dtype=np.float32),
        sample_rate_hz=16000,
        channels=1,
        duration_ms=duration_ms,
        quality=QualityMetrics(
            duration_seconds=duration_ms/1000.0,
            sample_rate_hz=16000,
            channels=1,
            rms_energy=0.1,
            peak_amplitude=0.5,
            clipping_rate=0.0,
            snr_estimate_db=20.0,
            quality_pass=True
        ),
        vad=VadMetrics(speech_present=True, speech_ratio=1.0, silence_ratio=0.0),
        spectral=SpectralFeatures(spectral_centroid_hz=1000.0, spectral_rolloff_hz=2000.0, zero_crossing_rate=0.1)
    )

def test_asr_insufficient_audio():
    # 50ms audio
    short_audio = _mock_audio(50)
    result = asr_service.transcribe_audio(short_audio)
    assert result["status"] == "INSUFFICIENT_AUDIO"
    assert result["transcript"] == ""

def test_asr_stream_accumulation():
    session_id = "test_session_1"
    
    # 1 second of audio
    chunk_1s = _mock_audio(1000)
    
    # Not enough to trigger ASR yet (threshold 3s)
    res1 = asr_service.transcribe_stream(session_id, chunk_1s, is_final=False)
    assert res1["status"] == "READY"
    assert res1["is_new"] == False
    
    # Send another 2.5 seconds to trigger ASR
    chunk_2_5s = _mock_audio(2500)
    res2 = asr_service.transcribe_stream(session_id, chunk_2_5s, is_final=False)
    # Should trigger because 1s + 2.5s >= 3s
    assert res2["status"] in ["TRANSCRIBED", "NO_SPEECH"]
    
    # Clean up
    asr_service.end_session(session_id)
    assert session_id not in asr_service._sessions

def test_asr_clean_failure():
    # Simulate a crash inside model transcription
    session_id = "test_error"
    chunk = _mock_audio(3125)
    
    # Temporarily break the model to test try/except
    old_model = asr_service._get_model
    try:
        def broken_get():
            raise RuntimeError("Model crashed")
        asr_service._get_model = broken_get
        
        res = asr_service.transcribe_stream(session_id, chunk, is_final=False)
        assert res["status"] == "ASR_ERROR"
        assert res["transcript"] == ""
    finally:
        asr_service._get_model = old_model
        asr_service.end_session(session_id)
