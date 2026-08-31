# Prosody and Spectral Intelligence Implementation Status

**Milestone:** PROMPT 6 — IMPLEMENT PROSODY + SPECTRAL INTELLIGENCE  
**Project:** Parakh Voice v2.0 (SIH 2026 Internal Hackathon MVP)  
**Layer:** Core Audio DSP Feature Extraction (`backend/app/dsp_features.py`)  

---

## 1. Features Implemented

### A. Prosodic Features (`ProsodyFeatures`)
1. **Fundamental Frequency / F0 Mean (`f0_mean_hz`)**: Frame-by-frame pitch estimation via normalized autocorrelation over 40 ms frames ($50\text{ Hz} - 500\text{ Hz}$ range) with median filtering to eliminate octave tracking errors.
2. **F0 Variance (`f0_variance`)**: Variance of voiced pitch trajectory in $\text{Hz}^2$.
3. **Pitch Stability Score (`pitch_stability_score`)**: Normalized $[0, 1]$ metric derived from coefficient of variation ($CV = \sigma_{F0}/\mu_{F0}$); penalizes unnatural robotic flatness as well as erratic vocoder pitch leaps.
4. **Local Jitter (`jitter` / `jitter_local`)**: Cycle-to-cycle pitch period perturbation relative to mean period length.
5. **Local Shimmer (`shimmer` / `shimmer_local`)**: Cycle-to-cycle peak amplitude perturbation relative to mean cycle amplitude.
6. **Speaking Rate (`speaking_rate` / `speaking_rate_syllables_per_sec`)**: Syllabic nuclei estimation via peak detection over smoothed speech energy envelopes, normalized by voiced speech duration.
7. **Pause Behavior (`pause_count` / `unnatural_pause_count`)**: Detection of contiguous unvoiced intervals $\ge 150\text{ ms}$ between speech bursts.
8. **Energy Dynamic Range (`energy_dynamic_range_db`)**: Difference between the 95th percentile and 5th percentile frame energy levels in dB.
9. **Prosody Anomaly Score (`prosody_anomaly_score`)**: Normalized $[0, 1]$ heuristic indicator flagging synthetic monotone flatness, vocoder boundary jitter, and unnatural pitch jumps.

### B. Spectral Features (`SpectralFeatures`)
1. **Spectral Centroid (`spectral_centroid_hz`)**: Center of mass of the frequency spectrum ($f_c = \frac{\sum f \cdot S(f)}{\sum S(f)}$).
2. **Spectral Rolloff (`spectral_rolloff_hz`)**: Frequency below which 85% of total power spectral density resides.
3. **Spectral Flux (`spectral_flux`)**: Average Euclidean difference between consecutive normalized STFT magnitude spectra (measures spectral frame transitions).
4. **Zero Crossing Rate (`zero_crossing_rate`)**: Rate of sign changes in the time-domain signal.
5. **High-Frequency Energy Ratio (`hf_energy_ratio` / `hf_energy_ratio_above_4khz`)**: Energy ratio above 4000 Hz relative to total energy.
6. **MFCC Representation (`mfcc_summary`)**: 13-band standard Mel-Frequency Cepstral Coefficients computed via triangular Mel filterbank and DCT type-2.
7. **MFCC Distance from Baseline (`mfcc_distance_from_baseline`)**: `null` (safely documented as no static global reference speaker baseline is configured).

---

## 2. Algorithms & Libraries Used

* **Libraries:** Standard `numpy` and `scipy.signal` / `scipy.fft` for high-performance vectorized execution without additional dependencies.
* **Autocorrelation Pitch Extraction:** $R(\tau) = \frac{\sum x[n]x[n+\tau]}{\sqrt{\sum x[n]^2 \sum x[n+\tau]^2}}$ evaluated over lag windows $\tau \in [32, 320]$ corresponding to $50\text{ Hz} - 500\text{ Hz}$ at 16 kHz.
* **Peak Detection:** `scipy.signal.find_peaks` with dynamic prominence thresholds for syllable nuclei counting.
* **Spectral Analysis:** Fast Fourier Transforms (`scipy.fft.rfft`) with Hanning / Hamming windowing.

---

## 3. Expected Inputs

* **Format:** Canonical 16,000 Hz, mono, float32 array in range $[-1.0, 1.0]$.
* **Input Modes:**
  1. Live Laptop Microphone (via 500 ms transport chunks aggregated into 1000 ms rolling windows).
  2. Uploaded Call Recordings (via single or multi-window ingestion).

---

## 4. Output Schemas

### `CanonicalAudio`
```json
{
  "session_id": "ses-1787936280-2262900a",
  "window_index": 2,
  "sample_rate_hz": 16000,
  "channels": 1,
  "duration_ms": 1000.0,
  "quality": {
    "duration_seconds": 1.0,
    "sample_rate_hz": 16000,
    "channels": 1,
    "rms_energy": 0.125,
    "peak_amplitude": 0.488,
    "clipping_rate": 0.0,
    "snr_estimate_db": 24.8,
    "quality_pass": true
  },
  "vad": {
    "speech_present": true,
    "speech_ratio": 0.85,
    "silence_ratio": 0.15
  },
  "spectral": {
    "spectral_centroid_hz": 1845.2,
    "spectral_rolloff_hz": 3420.0,
    "spectral_flux": 0.0048,
    "zero_crossing_rate": 0.042,
    "hf_energy_ratio_above_4khz": 0.124,
    "mfcc_summary": [-833.89, 79.38, 37.24, 12.69, -6.11, -16.70, -18.63, -14.69, -7.48, -2.09, 0.49, -1.03, -4.72],
    "mfcc_distance_from_baseline": null
  },
  "prosody": {
    "f0_mean_hz": 219.74,
    "f0_variance": 1.39,
    "pitch_stability_score": 0.648,
    "jitter": 0.0095,
    "shimmer": 0.1338,
    "speaking_rate": 5.36,
    "pause_count": 3,
    "energy_dynamic_range_db": 111.47,
    "prosody_anomaly_score": 0.3219
  }
}
```

---

## 5. Handling of Unavailable Measurements & Quality Gating

* **Silence / Low SNR:** When audio is silent, degraded, or contains $<3$ voiced frames, features that cannot be calculated reliably (`f0_mean_hz`, `jitter`, `shimmer`, `speaking_rate`, `prosody_anomaly_score`) return `null` / `None` rather than fabricated numbers or false anomalies.
* **Unvoiced Speech:** Unvoiced segments are omitted from pitch and perturbation calculations without raising exceptions.
* **Zero-division & NaNs:** Protected with epsilon guards ($+1e-10$), `np.nan_to_num`, and explicit bounds checking.

---

## 6. Execution Latency

* **Feature Extraction Time:** $\sim 2.5\text{ ms} - 4.5\text{ ms}$ per 1000 ms audio analysis window on CPU.
* **Overhead:** Extremely lightweight; easily fits within the 500 ms WebSocket delivery budget alongside AASIST-L ($\sim 130\text{ ms}$) and ECAPA-TDNN ($\sim 150\text{ ms}$).

---

## 7. Automated Test Results

* **Pytest Command:** `python -m pytest backend/tests -v`
* **Total Tests:** 73
* **Passed:** 73 (100%)
* **Failed:** 0
* **Execution Time:** 3.75s

---

## 8. Known Limitations

* **Speaking Rate:** Estimated using syllable envelope prominence; represents acoustic syllable nuclei density rather than formal phonetic transcription.
* **MFCC Baseline Distance:** `mfcc_distance_from_baseline` is set to `null` pending future corpus-level demographic baseline enrollment.

---

## 9. Exact Files Changed / Created

1. `backend/app/schemas.py`: Added `ProsodyFeatures` model, updated `SpectralFeatures` with flux, HF ratio, and MFCC summary fields, and updated `CanonicalAudio`.
2. `backend/app/dsp_features.py`: Implemented autocorrelation pitch tracking, jitter, shimmer, speaking rate, pause counting, dynamic range, spectral flux, MFCCs, and anomaly scoring.
3. `backend/app/main.py`: Integrated `prosody` and `spectral` features into WebSocket stream telemetry and `POST /api/call/upload` response payloads.
4. `backend/tests/test_dsp.py`: Added comprehensive unit and edge-case tests for all prosody and spectral features (73/73 tests passing).
5. `PROSODY_SPECTRAL_STATUS.md`: Created status documentation.

---

PROMPT 6:
PROSODY + SPECTRAL IMPLEMENTATION COMPLETE

PROSODY + SPECTRAL:
PASS — READY FOR CHECKPOINT
