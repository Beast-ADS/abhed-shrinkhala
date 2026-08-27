import pytest
import numpy as np
from app.voice_intelligence import AASISTInference, voice_intelligence_engine
from app.schemas import CanonicalAudio, QualityMetrics, VadMetrics, DetectorStatus, SpectralFeatures
import os
import onnxruntime as ort
from unittest import mock

@pytest.fixture
def dummy_canonical_audio():
    # 1000ms at 16000Hz = 16000 samples
    pcm_data = np.zeros(16000, dtype=np.float32)
    return CanonicalAudio(
        session_id="test_session",
        window_index=1,
        window_start_ms=0,
        window_end_ms=1000,
        duration_ms=1000,
        pcm_data=pcm_data.tolist(),
        quality=QualityMetrics(
            duration_seconds=1.0,
            sample_rate_hz=16000,
            channels=1,
            rms_energy=0.1,
            peak_amplitude=0.5,
            clipping_rate=0.0,
            snr_estimate_db=20.0,
            quality_pass=True
        ),
        vad=VadMetrics(
            speech_present=True,
            speech_ratio=1.0,
            silence_ratio=0.0
        ),
        spectral=SpectralFeatures(
            spectral_centroid=1000.0,
            spectral_rolloff=2000.0,
            zero_crossing_rate=0.1
        )
    )

def test_missing_model():
    engine = AASISTInference(model_path="nonexistent.onnx")
    assert engine.session is None
    
    res = engine.process_window("test", CanonicalAudio(
        session_id="test", window_index=1, window_start_ms=0, window_end_ms=1000, duration_ms=1000,
        pcm_data=[], quality=QualityMetrics(duration_seconds=1.0, sample_rate_hz=16000, channels=1, rms_energy=0.1, peak_amplitude=0.5, clipping_rate=0.0, snr_estimate_db=20.0, quality_pass=True),
        vad=VadMetrics(speech_present=True, speech_ratio=1.0, silence_ratio=0.0),
        spectral=SpectralFeatures(spectral_centroid=1000.0, spectral_rolloff=2000.0, zero_crossing_rate=0.1)
    ))
    assert res.detector_status == DetectorStatus.error

def test_vad_skipping(dummy_canonical_audio):
    dummy_canonical_audio.vad.speech_present = False
    engine = AASISTInference(model_path="dummy")
    # Mocking session to bypass None check
    engine.session = mock.MagicMock()
    res = engine.process_window("test_vad", dummy_canonical_audio)
    assert res.detector_status == DetectorStatus.skipped_silence

def test_quality_skipping(dummy_canonical_audio):
    dummy_canonical_audio.quality.quality_pass = False
    engine = AASISTInference(model_path="dummy")
    engine.session = mock.MagicMock()
    res = engine.process_window("test_qual", dummy_canonical_audio)
    assert res.detector_status == DetectorStatus.skipped_quality

def test_warmup_buffering(dummy_canonical_audio):
    engine = AASISTInference(model_path="dummy")
    engine.session = mock.MagicMock()
    
    # 1 chunk = 16000 samples. Target is 64600.
    res = engine.process_window("test_warmup", dummy_canonical_audio)
    assert res.detector_status == DetectorStatus.warming_up
    assert len(engine.buffers["test_warmup"]) == 16000

    # 2nd chunk -> appends 8000
    res = engine.process_window("test_warmup", dummy_canonical_audio)
    assert res.detector_status == DetectorStatus.warming_up
    assert len(engine.buffers["test_warmup"]) == 24000

def test_inference_mocked(dummy_canonical_audio):
    engine = AASISTInference(model_path="dummy", alpha=0.5)
    
    # Mock ORT Session
    mock_session = mock.MagicMock()
    mock_input = mock.MagicMock()
    mock_input.name = "input"
    mock_session.get_inputs.return_value = [mock_input]
    # Return logits where spoof (index 0) is higher
    mock_session.run.return_value = [np.array([[2.0, -1.0]], dtype=np.float32)]
    engine.session = mock_session
    
    # Force buffer to be full
    engine.buffers["test_inf"] = np.zeros(64600, dtype=np.float32)
    
    res = engine.process_window("test_inf", dummy_canonical_audio)
    
    assert res.detector_status == DetectorStatus.analyzed
    assert res.spoof_score > 0.9  # e^2 / (e^2 + e^-1) > 0.95
    assert res.smoothed_spoof_score == res.spoof_score
    
    # Second inference with genuine (index 1) higher
    mock_session.run.return_value = [np.array([[-2.0, 1.0]], dtype=np.float32)]
    res2 = engine.process_window("test_inf", dummy_canonical_audio)
    
    assert res2.detector_status == DetectorStatus.analyzed
    assert res2.spoof_score < 0.1
    # EMA smoothing: 0.5 * new + 0.5 * old
    assert 0.4 < res2.smoothed_spoof_score < 0.6

@pytest.mark.skipif(not os.path.exists("backend/models/aasist-l.onnx"), reason="Real model not found")
def test_real_model_inference(dummy_canonical_audio):
    # This uses the real downloaded model if available
    engine = AASISTInference(model_path="backend/models/aasist-l.onnx")
    assert engine.session is not None
    
    # Fill buffer
    engine.buffers["test_real"] = np.zeros(64600, dtype=np.float32)
    
    res = engine.process_window("test_real", dummy_canonical_audio)
    
    assert res.detector_status == DetectorStatus.analyzed
    assert 0.0 <= res.spoof_score <= 1.0
    assert 0.0 <= res.genuine_score <= 1.0
    assert np.isclose(res.spoof_score + res.genuine_score, 1.0)
    assert res.inference_latency_ms > 0
