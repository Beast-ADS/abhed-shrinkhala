import pytest
import numpy as np
from app.dsp_features import (
    pcm_to_float32,
    to_mono,
    resample_to_16khz,
    calculate_quality,
    detect_voice_activity,
    calculate_spectral_features,
    calculate_prosody_features,
    compute_mfcc,
    preprocess_audio
)
from app.schemas import CanonicalAudio, QualityMetrics, VadMetrics, SpectralFeatures, ProsodyFeatures


def test_pcm_to_float32_int16():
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
    data = np.array([[1.0, -1.0], [0.5, 0.5], [0.0, 1.0]])
    out = to_mono(data)
    assert out.shape == (3,)
    assert np.isclose(out[0], 0.0)
    assert np.isclose(out[1], 0.5)
    assert np.isclose(out[2], 0.5)

    data_mono = np.array([1.0, 0.5, 0.0])
    out_mono = to_mono(data_mono)
    assert out_mono.shape == (3,)


def test_resample_to_16khz():
    data_8k = np.zeros(8000, dtype=np.float32)
    out = resample_to_16khz(data_8k, 8000)
    assert out.shape == (16000,)
    assert out.dtype == np.float32

    data_48k = np.zeros(48000, dtype=np.float32)
    out2 = resample_to_16khz(data_48k, 48000)
    assert out2.shape == (16000,)

    data_16k = np.zeros(16000, dtype=np.float32)
    out3 = resample_to_16khz(data_16k, 16000)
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
    t = np.linspace(0, 1.0, 16000, endpoint=False)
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
    silence = np.zeros(16000, dtype=np.float32)
    vad_silence = detect_voice_activity(silence, sr)
    assert not vad_silence.speech_present
    assert vad_silence.speech_ratio == 0.0

    noise = np.random.normal(0, 0.1, 16000).astype(np.float32)
    vad_noise = detect_voice_activity(noise, sr)
    assert vad_noise.speech_present
    assert vad_noise.speech_ratio > 0.0


def test_spectral_features_detailed():
    sr = 16000
    t = np.linspace(0, 1.0, 16000, endpoint=False)
    
    # 1. Pure tone at 1000 Hz
    y_1k = 0.5 * np.sin(2 * np.pi * 1000 * t).astype(np.float32)
    spec_1k = calculate_spectral_features(y_1k, sr)
    
    assert 900.0 < spec_1k.spectral_centroid_hz < 1100.0
    assert 900.0 < spec_1k.spectral_rolloff_hz < 1500.0
    assert spec_1k.zero_crossing_rate > 0.0
    assert spec_1k.hf_energy_ratio < 0.05  # Energy at 1kHz is below 4kHz
    assert spec_1k.mfcc_summary is not None
    assert len(spec_1k.mfcc_summary) == 13
    assert spec_1k.mfcc_distance_from_baseline is None

    # 2. High-frequency noise above 4kHz
    y_high = 0.5 * np.sin(2 * np.pi * 5000 * t).astype(np.float32)
    spec_high = calculate_spectral_features(y_high, sr)
    assert spec_high.spectral_centroid_hz > 4500.0
    assert spec_high.hf_energy_ratio > 0.90  # Energy is mostly > 4kHz


def test_spectral_flux():
    sr = 16000
    t = np.linspace(0, 1.0, 16000, endpoint=False)
    
    # Frequency sweep (high spectral flux)
    f_sweep = np.linspace(200, 3000, 16000)
    sweep = 0.5 * np.sin(2 * np.pi * f_sweep * t).astype(np.float32)
    spec_sweep = calculate_spectral_features(sweep, sr)
    assert spec_sweep.spectral_flux > 0.0

    # Constant sine wave (lower spectral flux)
    const = 0.5 * np.sin(2 * np.pi * 440 * t).astype(np.float32)
    spec_const = calculate_spectral_features(const, sr)
    assert spec_const.spectral_flux >= 0.0


def test_prosody_features_harmonic_voice():
    sr = 16000
    t = np.linspace(0, 2.0, 32000, endpoint=False)
    
    # Harmonic voice: fundamental 200 Hz + harmonics + amplitude modulation (3 Hz syllable rhythm)
    f0 = 200.0
    harmonic_signal = (
        0.5 * np.sin(2 * np.pi * f0 * t) +
        0.25 * np.sin(2 * np.pi * 2 * f0 * t) +
        0.15 * np.sin(2 * np.pi * 3 * f0 * t)
    )
    env = np.maximum(0.0, np.sin(2 * np.pi * 3.0 * t)) ** 1.5
    voice_audio = (harmonic_signal * env).astype(np.float32)
    
    q = calculate_quality(voice_audio, sr)
    v = detect_voice_activity(voice_audio, sr)
    prosody = calculate_prosody_features(voice_audio, sr, vad=v, quality=q)

    assert prosody.f0_mean_hz is not None
    assert 170.0 < prosody.f0_mean_hz < 230.0  # Captures ~200 Hz
    assert prosody.f0_variance is not None
    assert prosody.pitch_stability_score is not None
    assert 0.0 <= prosody.pitch_stability_score <= 1.0
    assert prosody.jitter is not None
    assert prosody.shimmer is not None
    assert prosody.speaking_rate is not None
    assert 1.0 <= prosody.speaking_rate <= 8.0  # Syllabic envelope rate
    assert prosody.energy_dynamic_range_db > 5.0
    assert prosody.prosody_anomaly_score is not None
    assert 0.0 <= prosody.prosody_anomaly_score <= 1.0


def test_prosody_silence_handling():
    sr = 16000
    silence = np.zeros(16000, dtype=np.float32)
    q = calculate_quality(silence, sr)
    v = detect_voice_activity(silence, sr)
    
    prosody = calculate_prosody_features(silence, sr, vad=v, quality=q)
    assert prosody.f0_mean_hz is None
    assert prosody.f0_variance is None
    assert prosody.pitch_stability_score is None
    assert prosody.jitter is None
    assert prosody.shimmer is None
    assert prosody.speaking_rate is None
    assert prosody.prosody_anomaly_score is None


def test_prosody_short_audio_and_edge_cases():
    sr = 16000
    # 1. Very short (10ms)
    short_data = np.zeros(160, dtype=np.float32)
    p_short = calculate_prosody_features(short_data, sr)
    assert p_short.f0_mean_hz is None

    # 2. White noise (unvoiced, no clear pitch)
    noise = np.random.normal(0, 0.2, 16000).astype(np.float32)
    p_noise = calculate_prosody_features(noise, sr)
    # White noise should not produce confident pitch track
    if p_noise.f0_mean_hz is not None:
        assert p_noise.pitch_stability_score is not None


def test_pause_detection():
    sr = 16000
    # 1 sec speech + 0.3 sec silence (300ms > 150ms) + 1 sec speech
    t_speech = np.linspace(0, 1.0, 16000, endpoint=False)
    speech = (0.5 * np.sin(2 * np.pi * 220 * t_speech)).astype(np.float32)
    silence = np.zeros(4800, dtype=np.float32)  # 300ms
    audio = np.concatenate([speech, silence, speech])
    
    q = calculate_quality(audio, sr)
    v = detect_voice_activity(audio, sr)
    prosody = calculate_prosody_features(audio, sr, vad=v, quality=q)
    
    assert prosody.pause_count >= 1


def test_preprocess_audio_end_to_end():
    # 1 second of 16kHz stereo converted to CanonicalAudio
    sr = 16000
    t = np.linspace(0, 1.0, 16000, endpoint=False)
    channel1 = (0.5 * np.sin(2 * np.pi * 300 * t) * 32767).astype(np.int16)
    channel2 = channel1.copy()
    stereo_data = np.stack([channel1, channel2], axis=1)

    canonical = preprocess_audio(stereo_data, orig_sr=sr, source_type="mic")
    
    assert isinstance(canonical, CanonicalAudio)
    assert canonical.sample_rate_hz == 16000
    assert canonical.channels == 1
    assert canonical.duration_ms == 1000.0
    assert canonical.quality is not None
    assert canonical.vad is not None
    assert canonical.spectral is not None
    assert canonical.prosody is not None
    assert canonical.spectral.spectral_centroid_hz > 0
    assert canonical.spectral.mfcc_summary is not None
    assert len(canonical.spectral.mfcc_summary) == 13
    assert canonical.prosody.f0_mean_hz is not None
    assert 250.0 < canonical.prosody.f0_mean_hz < 350.0
