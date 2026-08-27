import pytest
import numpy as np
from app.dsp_features import (
    pcm_to_float32,
    to_mono,
    resample_to_16khz,
    calculate_quality,
    detect_voice_activity,
    calculate_spectral_features,
    preprocess_audio
)

def test_pcm_to_float32_int16():
    # 16-bit max is 32767
    data = np.array([0, 32767, -32768], dtype=np.int16)
    out = pcm_to_float32(data)
    assert out.dtype == np.float32
    assert np.isclose(out[0], 0.0)
    assert np.isclose(out[1], 1.0, atol=1e-4)
    assert np.isclose(out[2], -1.0, atol=1e-4)

def test_pcm_to_float32_bytes():
    data = np.array([0, 32767, -32768], dtype=np.int16).tobytes()
    out = pcm_to_float32(data, dtype_str='int16')
    assert out.dtype == np.float32
    assert len(out) == 3

def test_pcm_to_float32_nan_inf():
    data = np.array([0.0, np.nan, np.inf, -np.inf], dtype=np.float32)
    out = pcm_to_float32(data)
    assert np.isclose(out[0], 0.0)
    assert np.isclose(out[1], 0.0)
    assert np.isclose(out[2], 1.0)
    assert np.isclose(out[3], -1.0)

def test_to_mono():
    # Stereo
    data = np.array([[1.0, -1.0], [0.5, 0.5], [0.0, 1.0]])
    out = to_mono(data)
    assert out.shape == (3,)
    assert np.isclose(out[0], 0.0)
    assert np.isclose(out[1], 0.5)
    assert np.isclose(out[2], 0.5)

    # Mono
    data = np.array([1.0, 0.5, 0.0])
    out = to_mono(data)
    assert out.shape == (3,)

def test_resample_to_16khz():
    # 1 sec of 8kHz
    data = np.zeros(8000, dtype=np.float32)
    out = resample_to_16khz(data, 8000)
    assert out.shape == (16000,)
    assert out.dtype == np.float32

    # 1 sec of 48kHz
    data2 = np.zeros(48000, dtype=np.float32)
    out2 = resample_to_16khz(data2, 48000)
    assert out2.shape == (16000,)

    # 16kHz (no change)
    data3 = np.zeros(16000, dtype=np.float32)
    out3 = resample_to_16khz(data3, 16000)
    assert out3.shape == (16000,)

def test_calculate_quality():
    sr = 16000
    # Silence
    silence = np.zeros(16000, dtype=np.float32)
    q_silence = calculate_quality(silence, sr)
    assert not q_silence.quality_pass
    assert q_silence.rms_energy == 0.0
    assert q_silence.clipping_rate == 0.0

    # Clipped sine wave
    t = np.linspace(0, 1.0, 16000)
    clipped = 2.0 * np.sin(2 * np.pi * 440 * t)
    clipped = np.clip(clipped, -1.0, 1.0).astype(np.float32)
    q_clip = calculate_quality(clipped, sr)
    assert not q_clip.quality_pass
    assert q_clip.clipping_rate > 0.05
    assert q_clip.peak_amplitude == 1.0

    # Normal wave
    normal = 0.5 * np.sin(2 * np.pi * 440 * t).astype(np.float32)
    q_normal = calculate_quality(normal, sr)
    assert q_normal.quality_pass
    assert q_normal.clipping_rate == 0.0
    assert 0.1 < q_normal.rms_energy < 0.5

def test_detect_voice_activity():
    sr = 16000
    # Silence
    silence = np.zeros(16000, dtype=np.float32)
    vad_silence = detect_voice_activity(silence, sr)
    assert not vad_silence.speech_present
    assert vad_silence.speech_ratio == 0.0

    # Continuous noise / speech
    noise = np.random.normal(0, 0.1, 16000).astype(np.float32)
    vad_noise = detect_voice_activity(noise, sr)
    assert vad_noise.speech_present
    assert vad_noise.speech_ratio > 0.0

def test_calculate_spectral_features():
    sr = 16000
    t = np.linspace(0, 1.0, 16000)
    # High frequency wave
    y = np.sin(2 * np.pi * 4000 * t).astype(np.float32)
    spec = calculate_spectral_features(y, sr)
    assert spec.spectral_centroid > 0.0
    assert spec.spectral_rolloff > 0.0
    assert spec.zero_crossing_rate > 0.0

def test_preprocess_audio():
    # 500ms of stereo 8kHz
    data = np.zeros((4000, 2), dtype=np.int16)
    data[:, 0] = 16384
    canonical = preprocess_audio(data, orig_sr=8000, source_type="test")
    
    assert canonical.sample_rate_hz == 16000
    assert canonical.channels == 1
    assert canonical.duration_ms == 500.0
    assert canonical.pcm_data.shape == (8000,)
    assert canonical.pcm_data.dtype == np.float32
    assert canonical.source_type == "test"
    assert canonical.quality is not None
    assert canonical.vad is not None
    assert canonical.spectral is not None
