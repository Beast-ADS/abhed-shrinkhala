import numpy as np
import scipy.signal
import scipy.fft
from typing import Union, Tuple
from .schemas import CanonicalAudio, QualityMetrics, VadMetrics, SpectralFeatures

def pcm_to_float32(data: Union[bytes, np.ndarray], dtype_str: str = 'int16') -> np.ndarray:
    """
    Converts raw PCM data (bytes or numpy array) to a normalized float32 array [-1.0, 1.0].
    Safely handles NaNs and Infs.
    """
    if isinstance(data, bytes):
        arr = np.frombuffer(data, dtype=dtype_str)
    else:
        arr = data

    if arr.size == 0:
        return np.array([], dtype=np.float32)

    if arr.dtype.kind == 'i':
        # Integer to float
        max_val = float(np.iinfo(arr.dtype).max)
        arr_f = arr.astype(np.float32) / max_val
    elif arr.dtype.kind == 'f':
        arr_f = arr.astype(np.float32)
    else:
        raise ValueError(f"Unsupported dtype: {arr.dtype}")

    # Sanitize
    arr_f = np.nan_to_num(arr_f, nan=0.0, posinf=1.0, neginf=-1.0)
    arr_f = np.clip(arr_f, -1.0, 1.0)
    return arr_f

def to_mono(data: np.ndarray) -> np.ndarray:
    """
    Averages multi-channel audio to mono.
    """
    if data.ndim > 1 and data.shape[1] > 1:
        return np.mean(data, axis=1)
    return data.flatten()

def resample_to_16khz(data: np.ndarray, orig_sr: int) -> np.ndarray:
    """
    Resamples audio to 16000 Hz.
    """
    TARGET_SR = 16000
    if orig_sr == TARGET_SR or data.size == 0:
        return data

    # Calculate number of target samples
    duration = data.size / orig_sr
    num_samples = int(duration * TARGET_SR)
    
    resampled = scipy.signal.resample(data, num_samples)
    return resampled.astype(np.float32)

def calculate_quality(data: np.ndarray, sr: int) -> QualityMetrics:
    """
    Calculates basic quality metrics.
    """
    if data.size == 0:
        return QualityMetrics(
            duration_seconds=0.0, sample_rate_hz=sr, channels=1,
            rms_energy=0.0, peak_amplitude=0.0, clipping_rate=0.0,
            snr_estimate_db=0.0, quality_pass=False
        )

    duration_sec = data.size / sr
    rms_energy = float(np.sqrt(np.mean(data**2)))
    peak_amplitude = float(np.max(np.abs(data)))
    
    # Clipping rate: percentage of samples near max amplitude
    clipping_threshold = 0.99
    clipping_rate = float(np.mean(np.abs(data) >= clipping_threshold))
    
    # Approximate SNR: estimate noise floor as the 5th percentile of frame energies
    # and signal as the 95th percentile
    frame_len = max(1, int(sr * 0.02))  # 20ms frames
    num_frames = data.size // frame_len
    if num_frames > 2:
        frames = data[:num_frames * frame_len].reshape((num_frames, frame_len))
        energies = np.sum(frames**2, axis=1)
        noise_floor = np.percentile(energies, 5) + 1e-10
        signal_level = np.percentile(energies, 95) + 1e-10
        snr_estimate_db = float(10 * np.log10(signal_level / noise_floor))
    else:
        snr_estimate_db = 0.0

    quality_pass = True
    if rms_energy < 0.001:  # effectively silent
        quality_pass = False
    if clipping_rate > 0.05:  # highly clipped
        quality_pass = False

    return QualityMetrics(
        duration_seconds=duration_sec,
        sample_rate_hz=sr,
        channels=1,
        rms_energy=rms_energy,
        peak_amplitude=peak_amplitude,
        clipping_rate=clipping_rate,
        snr_estimate_db=snr_estimate_db,
        quality_pass=quality_pass
    )

def detect_voice_activity(data: np.ndarray, sr: int) -> VadMetrics:
    """
    Simple energy-based Voice Activity Detection.
    """
    if data.size == 0:
        return VadMetrics(speech_present=False, speech_ratio=0.0, silence_ratio=1.0)
        
    frame_len = int(sr * 0.02)  # 20ms
    if data.size < frame_len:
        return VadMetrics(speech_present=False, speech_ratio=0.0, silence_ratio=1.0)

    num_frames = data.size // frame_len
    frames = data[:num_frames * frame_len].reshape((num_frames, frame_len))
    energies = np.sum(frames**2, axis=1)
    
    # Threshold based on moving average or fixed min
    avg_energy = np.mean(energies)
    # Threshold for speech is e.g. 0.1 * avg_energy or absolute min
    threshold = max(0.0001, 0.5 * avg_energy)
    
    is_speech = energies > threshold
    speech_frames = np.sum(is_speech)
    speech_ratio = float(speech_frames / num_frames)
    silence_ratio = 1.0 - speech_ratio
    speech_present = speech_ratio > 0.05  # At least 5% speech

    return VadMetrics(
        speech_present=speech_present,
        speech_ratio=speech_ratio,
        silence_ratio=silence_ratio
    )

def calculate_spectral_features(data: np.ndarray, sr: int) -> SpectralFeatures:
    """
    Calculates basic spectral features: centroid, rolloff, ZCR.
    """
    if data.size == 0:
        return SpectralFeatures(spectral_centroid=0.0, spectral_rolloff=0.0, zero_crossing_rate=0.0)

    # Zero Crossing Rate
    zcr = float(np.mean(np.abs(np.diff(np.sign(data))))) / 2.0
    
    # FFT for spectral features
    freqs = scipy.fft.rfftfreq(data.size, 1/sr)
    fft_vals = np.abs(scipy.fft.rfft(data))
    
    sum_fft = np.sum(fft_vals)
    if sum_fft == 0:
        return SpectralFeatures(spectral_centroid=0.0, spectral_rolloff=0.0, zero_crossing_rate=zcr)
        
    # Spectral Centroid
    centroid = float(np.sum(freqs * fft_vals) / sum_fft)
    
    # Spectral Rolloff (85%)
    cumsum = np.cumsum(fft_vals)
    rolloff_idx = np.searchsorted(cumsum, 0.85 * sum_fft)
    rolloff = float(freqs[min(rolloff_idx, len(freqs)-1)])

    return SpectralFeatures(
        spectral_centroid=centroid,
        spectral_rolloff=rolloff,
        zero_crossing_rate=zcr
    )

def preprocess_audio(
    raw_data: Union[bytes, np.ndarray], 
    orig_sr: int, 
    source_type: str,
    session_id: str = None,
    window_index: int = 0,
    window_start_ms: float = 0.0,
    dtype_str: str = 'int16'
) -> CanonicalAudio:
    """
    Master pipeline: Convert -> Mono -> Resample -> Quality -> VAD -> Spectral -> CanonicalAudio.
    """
    TARGET_SR = 16000
    
    # 1. Convert to float32
    f_data = pcm_to_float32(raw_data, dtype_str)
    
    # 2. To mono
    f_data = to_mono(f_data)
    
    # 3. Resample
    f_data = resample_to_16khz(f_data, orig_sr)
    
    # Calculate features
    quality = calculate_quality(f_data, TARGET_SR)
    vad = detect_voice_activity(f_data, TARGET_SR)
    spectral = calculate_spectral_features(f_data, TARGET_SR)
    
    duration_ms = quality.duration_seconds * 1000.0
    
    return CanonicalAudio(
        session_id=session_id,
        window_index=window_index,
        sample_rate_hz=TARGET_SR,
        channels=1,
        pcm_data=f_data,
        duration_ms=duration_ms,
        window_start_ms=window_start_ms,
        window_end_ms=window_start_ms + duration_ms,
        quality=quality,
        vad=vad,
        spectral=spectral,
        source_type=source_type
    )
