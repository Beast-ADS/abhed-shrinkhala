import numpy as np
import scipy.signal
import scipy.fft
from typing import Union, Tuple, Optional, List
from .schemas import CanonicalAudio, QualityMetrics, VadMetrics, SpectralFeatures, ProsodyFeatures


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
    Calculates basic audio quality metrics (RMS, peak, clipping rate, SNR).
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
    Energy-based Voice Activity Detection.
    """
    if data.size == 0:
        return VadMetrics(speech_present=False, speech_ratio=0.0, silence_ratio=1.0)
        
    frame_len = int(sr * 0.02)  # 20ms
    if data.size < frame_len:
        return VadMetrics(speech_present=False, speech_ratio=0.0, silence_ratio=1.0)

    num_frames = data.size // frame_len
    frames = data[:num_frames * frame_len].reshape((num_frames, frame_len))
    energies = np.sum(frames**2, axis=1)
    
    # Threshold based on moving average and absolute floor
    avg_energy = np.mean(energies)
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


def compute_mfcc(data: np.ndarray, sr: int, num_mfcc: int = 13, num_filters: int = 20) -> Tuple[Optional[List[float]], Optional[float]]:
    """
    Extracts 13 standard Mel-Frequency Cepstral Coefficients (MFCCs).
    Returns (mfcc_summary_vector, mfcc_distance_from_baseline).
    Note: mfcc_distance_from_baseline is None because no global reference speaker baseline is configured.
    """
    if data.size < int(sr * 0.025):  # less than 25ms
        return None, None

    frame_len = int(sr * 0.025)  # 25ms = 400 samples
    hop_len = int(sr * 0.010)    # 10ms = 160 samples
    n_fft = 512

    num_frames = max(1, (data.size - frame_len) // hop_len + 1)
    if num_frames < 1:
        return None, None

    # Construct Mel filterbank
    low_freq_mel = 0
    high_freq_mel = 2595 * np.log10(1 + (sr / 2) / 700)
    mel_points = np.linspace(low_freq_mel, high_freq_mel, num_filters + 2)
    hz_points = 700 * (10**(mel_points / 2595) - 1)
    bins = np.floor((n_fft + 1) * hz_points / sr).astype(int)

    fbank = np.zeros((num_filters, int(n_fft / 2 + 1)), dtype=np.float32)
    for m in range(1, num_filters + 1):
        f_m_minus = bins[m - 1]
        f_m = bins[m]
        f_m_plus = bins[m + 1]

        for k in range(f_m_minus, f_m):
            if f_m != f_m_minus:
                fbank[m - 1, k] = (k - bins[m - 1]) / (bins[m] - bins[m - 1])
        for k in range(f_m, f_m_plus):
            if f_m_plus != f_m:
                fbank[m - 1, k] = (bins[m + 1] - k) / (bins[m + 1] - bins[m])

    # Extract framed STFT power spectra
    frames = []
    window = np.hamming(frame_len)
    for i in range(num_frames):
        start = i * hop_len
        end = start + frame_len
        if end <= data.size:
            frame = data[start:end] * window
            frames.append(frame)

    if not frames:
        return None, None

    frames = np.array(frames)
    mag_spectra = np.abs(scipy.fft.rfft(frames, n=n_fft))
    pow_spectra = (1.0 / n_fft) * (mag_spectra ** 2)

    filter_banks = np.dot(pow_spectra, fbank.T)
    filter_banks = np.where(filter_banks == 0, np.finfo(float).eps, filter_banks)
    filter_banks = 20 * np.log10(filter_banks)

    # Discrete Cosine Transform (DCT type 2)
    mfcc = scipy.fft.dct(filter_banks, type=2, axis=1, norm='ortho')[:, :num_mfcc]
    
    # Summary vector (mean across time frames)
    mfcc_summary = np.mean(mfcc, axis=0).astype(float).tolist()
    mfcc_summary = [round(v, 4) for v in mfcc_summary]

    return mfcc_summary, None


def calculate_spectral_features(data: np.ndarray, sr: int) -> SpectralFeatures:
    """
    Calculates comprehensive spectral features:
    - Spectral Centroid (Hz)
    - Spectral Rolloff (85% energy in Hz)
    - Spectral Flux (frame-to-frame spectral variation)
    - Zero Crossing Rate
    - High-Frequency Energy Ratio (>4 kHz energy vs total)
    - 13-band MFCC summary representation
    """
    if data.size == 0:
        return SpectralFeatures()

    # Zero Crossing Rate
    zcr = float(np.mean(np.abs(np.diff(np.sign(data))))) / 2.0
    
    # FFT for spectral features
    n_fft = 512
    freqs = scipy.fft.rfftfreq(data.size, 1 / sr)
    fft_vals = np.abs(scipy.fft.rfft(data))
    
    sum_fft = np.sum(fft_vals)
    if sum_fft == 0:
        return SpectralFeatures(zero_crossing_rate=round(zcr, 4))
        
    # Spectral Centroid
    centroid = float(np.sum(freqs * fft_vals) / sum_fft)
    
    # Spectral Rolloff (85%)
    cumsum = np.cumsum(fft_vals)
    rolloff_idx = np.searchsorted(cumsum, 0.85 * sum_fft)
    rolloff = float(freqs[min(rolloff_idx, len(freqs) - 1)])

    # High-Frequency Energy Ratio (> 4000 Hz)
    hf_cutoff = 4000.0
    hf_mask = freqs >= hf_cutoff
    total_energy = np.sum(fft_vals**2) + 1e-10
    hf_energy = np.sum(fft_vals[hf_mask]**2)
    hf_energy_ratio = float(hf_energy / total_energy)

    # Spectral Flux across 20ms frames with 10ms hop
    frame_len = int(sr * 0.020)
    hop_len = int(sr * 0.010)
    num_frames = max(1, (data.size - frame_len) // hop_len + 1)
    
    spectral_flux = 0.0
    if num_frames > 1:
        spectrogram = []
        window = np.hanning(frame_len)
        for i in range(num_frames):
            start = i * hop_len
            end = start + frame_len
            if end <= data.size:
                frame_fft = np.abs(scipy.fft.rfft(data[start:end] * window, n=n_fft))
                norm_fft = frame_fft / (np.sum(frame_fft) + 1e-10)
                spectrogram.append(norm_fft)
        
        if len(spectrogram) > 1:
            spectrogram = np.array(spectrogram)
            diffs = np.diff(spectrogram, axis=0)
            spectral_flux = float(np.mean(np.sum(diffs**2, axis=1)))

    # Compute MFCCs
    mfcc_summary, mfcc_distance = compute_mfcc(data, sr)

    return SpectralFeatures(
        spectral_centroid=round(centroid, 2),
        spectral_centroid_hz=round(centroid, 2),
        spectral_rolloff=round(rolloff, 2),
        spectral_rolloff_hz=round(rolloff, 2),
        spectral_flux=round(spectral_flux, 6),
        zero_crossing_rate=round(zcr, 4),
        hf_energy_ratio=round(hf_energy_ratio, 4),
        hf_energy_ratio_above_4khz=round(hf_energy_ratio, 4),
        mfcc_summary=mfcc_summary,
        mfcc_distance_from_baseline=mfcc_distance
    )


def calculate_prosody_features(
    data: np.ndarray, 
    sr: int, 
    vad: Optional[VadMetrics] = None, 
    quality: Optional[QualityMetrics] = None
) -> ProsodyFeatures:
    """
    Calculates deterministic prosodic features for speech audio:
    - Fundamental Frequency (F0 mean, F0 variance) via autocorrelation pitch tracking
    - Pitch stability score
    - Local Jitter (period perturbation)
    - Local Shimmer (amplitude perturbation)
    - Speaking rate (syllables/sec via energy envelope nuclei detection)
    - Pause behavior (>150ms inter-speech silences)
    - Energy dynamic range (dB)
    - Normalized prosody anomaly score
    """
    if data.size < int(sr * 0.05):  # Less than 50ms
        return ProsodyFeatures()

    # If audio quality is failed or silent, return safe empty prosody features
    if quality is not None and not quality.quality_pass:
        return ProsodyFeatures(energy_dynamic_range_db=0.0)

    # 1. Pitch / F0 Estimation via Normalized Autocorrelation
    frame_len = int(sr * 0.040)  # 40ms frame (640 samples @ 16kHz)
    hop_len = int(sr * 0.010)    # 10ms hop (160 samples @ 16kHz)
    
    min_f0 = 50.0   # Hz -> max lag = 320 samples @ 16kHz
    max_f0 = 500.0  # Hz -> min lag = 32 samples @ 16kHz
    min_lag = int(sr / max_f0)
    max_lag = int(sr / min_f0)

    num_frames = max(1, (data.size - frame_len) // hop_len + 1)
    
    f0_list = []
    periods_list = []
    peak_amps_list = []
    frame_energies = []
    is_speech_frame = []

    for i in range(num_frames):
        start = i * hop_len
        end = start + frame_len
        if end > data.size:
            break
            
        frame = data[start:end]
        frame_rms = float(np.sqrt(np.mean(frame**2)))
        frame_energies.append(frame_rms)
        
        # Voicing detection threshold
        if frame_rms < 0.005:
            is_speech_frame.append(False)
            continue
            
        is_speech_frame.append(True)

        # Autocorrelation
        corr = np.correlate(frame, frame, mode='full')
        corr = corr[len(corr) // 2:]
        norm_factor = corr[0] + 1e-10
        corr = corr / norm_factor

        # Peak picking in valid pitch lag window
        if max_lag < len(corr):
            search_window = corr[min_lag:max_lag]
            if len(search_window) > 0:
                best_lag_offset = np.argmax(search_window)
                peak_val = search_window[best_lag_offset]
                best_lag = min_lag + best_lag_offset
                
                # Voiced threshold
                if peak_val >= 0.35:
                    f0 = float(sr / best_lag)
                    f0_list.append(f0)
                    periods_list.append(best_lag)
                    peak_amps_list.append(float(np.max(np.abs(frame))))

    # 2. Energy Dynamic Range in dB
    if frame_energies:
        energies_arr = np.array(frame_energies)
        p95 = np.percentile(energies_arr, 95) + 1e-6
        p5 = np.percentile(energies_arr, 5) + 1e-6
        energy_dynamic_range_db = float(20 * np.log10(p95 / p5))
        energy_dynamic_range_db = max(0.0, round(energy_dynamic_range_db, 2))
    else:
        energy_dynamic_range_db = 0.0

    # 3. Pause Behavior (>150ms contiguous silence gaps)
    # 150ms = 15 frames of 10ms
    pause_count = 0
    silence_run = 0
    for speech_flag in is_speech_frame:
        if not speech_flag:
            silence_run += 1
        else:
            if silence_run >= 15:  # >= 150ms
                pause_count += 1
            silence_run = 0
    if silence_run >= 15:
        pause_count += 1

    # 4. Speaking Rate Estimation (syllabic envelope nuclei peak count)
    speaking_rate = None
    if np.sum(is_speech_frame) >= 10:  # At least 100ms of speech
        # Extract smoothed envelope in speech band
        env = np.abs(data)
        kernel_size = int(sr * 0.05)  # 50ms smoothing
        if kernel_size > 1 and len(env) > kernel_size:
            smoothed_env = np.convolve(env, np.hanning(kernel_size) / (kernel_size / 2), mode='same')
            min_dist = int(sr * 0.12)  # min 120ms between syllables (~max 8.3 syllables/sec)
            peaks, _ = scipy.signal.find_peaks(smoothed_env, prominence=0.04 * np.max(smoothed_env), distance=min_dist)
            speech_dur_sec = max(0.2, float(np.sum(is_speech_frame) * hop_len / sr))
            speaking_rate = round(float(len(peaks) / speech_dur_sec), 2)
            speaking_rate = min(10.0, max(0.5, speaking_rate))

    # 5. Pitch Statistics, Jitter, Shimmer, and Stability
    f0_mean_hz = None
    f0_variance = None
    pitch_stability_score = None
    jitter = None
    shimmer = None
    prosody_anomaly_score = None

    if len(f0_list) >= 3:
        # Median filter on F0 to reduce octave jump noise
        f0_arr = np.array(f0_list)
        if len(f0_arr) >= 3:
            f0_arr = scipy.signal.medfilt(f0_arr, kernel_size=3)
            
        f0_mean_hz = round(float(np.mean(f0_arr)), 2)
        f0_variance = round(float(np.var(f0_arr)), 2)
        f0_std = float(np.std(f0_arr))

        # Coefficient of variation CV = std / mean
        cv = f0_std / (f0_mean_hz + 1e-10)
        # Stability score in [0, 1]: natural speech has CV ~ 0.10 - 0.25
        stability = float(np.exp(-3.0 * abs(cv - 0.15)))
        pitch_stability_score = round(min(1.0, max(0.0, stability)), 4)

        # Local Jitter: average absolute difference between adjacent periods / mean period
        periods_arr = np.array(periods_list, dtype=np.float32)
        period_diffs = np.abs(np.diff(periods_arr))
        jitter = float(np.mean(period_diffs) / (np.mean(periods_arr) + 1e-10))
        jitter = round(jitter, 4)

        # Local Shimmer: average absolute difference between adjacent peak amplitudes / mean amplitude
        amps_arr = np.array(peak_amps_list, dtype=np.float32)
        amp_diffs = np.abs(np.diff(amps_arr))
        shimmer = float(np.mean(amp_diffs) / (np.mean(amps_arr) + 1e-10))
        shimmer = round(shimmer, 4)

        # Conservative Prototype Prosody Anomaly Score in [0, 1]
        # (Monotone robotic F0 or vocoder jitter/shimmer boundary artifacts)
        anomaly = 0.0
        if cv < 0.03:  # Excessively flat monotone
            anomaly += 0.35 * (1.0 - cv / 0.03)
        elif cv > 0.45:  # Erratic unnatural pitch jumps
            anomaly += 0.25 * min(1.0, (cv - 0.45) / 0.30)

        if jitter > 0.06:
            anomaly += 0.25 * min(1.0, (jitter - 0.06) / 0.06)
        if shimmer > 0.12:
            anomaly += 0.25 * min(1.0, (shimmer - 0.12) / 0.10)

        prosody_anomaly_score = round(float(min(1.0, max(0.0, anomaly))), 4)

    return ProsodyFeatures(
        f0_mean_hz=f0_mean_hz,
        f0_variance=f0_variance,
        pitch_stability_score=pitch_stability_score,
        jitter=jitter,
        jitter_local=jitter,
        shimmer=shimmer,
        shimmer_local=shimmer,
        speaking_rate=speaking_rate,
        speaking_rate_syllables_per_sec=speaking_rate,
        pause_count=pause_count,
        unnatural_pause_count=pause_count,
        energy_dynamic_range_db=energy_dynamic_range_db,
        prosody_anomaly_score=prosody_anomaly_score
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
    Master pipeline: Convert -> Mono -> Resample -> Quality -> VAD -> Spectral -> Prosody -> CanonicalAudio.
    """
    TARGET_SR = 16000
    
    # 1. Convert to float32
    f_data = pcm_to_float32(raw_data, dtype_str)
    
    # 2. To mono
    f_data = to_mono(f_data)
    
    # 3. Resample
    f_data = resample_to_16khz(f_data, orig_sr)
    
    # 4. Calculate features
    quality = calculate_quality(f_data, TARGET_SR)
    vad = detect_voice_activity(f_data, TARGET_SR)
    spectral = calculate_spectral_features(f_data, TARGET_SR)
    prosody = calculate_prosody_features(f_data, TARGET_SR, vad=vad, quality=quality)
    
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
        prosody=prosody,
        source_type=source_type
    )
