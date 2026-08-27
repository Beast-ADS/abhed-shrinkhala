# Parakh Voice: Voice Intelligence & Feature Contract

**Document Version:** 3.0.0-FROZEN (Validated by Lead Engineer)  
**Layer:** Core Audio DSP & Neural Inference Engine  
**Consumers:** Risk Engine (Module 4), Live Audio Gateway (Module 1)

---

## 1. Input Specification (What the Model Layer Receives)

The voice intelligence layer receives rolling, preprocessed audio arrays from the Live Audio Gateway (Module 1).

*   **Transport Chunk Size:** 500 ms PCM chunk ($8,000$ samples @ 16kHz, signed 16-bit).
*   **Analysis Window:** Configurable rolling window buffer (Default: 1.0s to 3.0s window, e.g. $16,000$ to $48,000$ samples @ 16kHz float32, stepping every 500ms chunk).

```python
from dataclasses import dataclass
from typing import Optional
import numpy as np

@dataclass(frozen=True)
class AudioAnalysisWindow:
    session_id: str                      # Active call session identifier
    window_index: int                    # Monotonically increasing sequence number
    sample_rate_hz: int                  # Strict standard: 16000 Hz
    pcm_data: np.ndarray                 # 1D float32 array normalized to [-1.0, 1.0] (16,000 - 48,000 samples)
    duration_ms: float                   # Window length (1000ms - 3000ms)
    claimed_speaker_id: Optional[str]    # Claimed user identity for speaker verification (if provided)
    reference_embedding: Optional[list]  # Enrolled 192D/512D biometric embedding (RAM-only vector reference)
    window_start_ms: float               # Relative timestamp from call start
    window_end_ms: float                 # Relative timestamp from call start
```

---

## 2. Output Specification (What the Voice Layer Returns)

The inference layer produces a comprehensive, calibrated feature contract with zero side-effects.

```json
{
  "contract_version": "2.1.0",
  "session_id": "SES-98A4F102CD",
  "window_index": 42,
  "timestamps": {
    "window_start_ms": 20000.0,
    "window_end_ms": 22000.0,
    "inference_latency_ms": 145.2
  },
  "deepfake": {
    "raw_score": 0.9412,
    "calibrated_band": "high",
    "is_synthetic": true,
    "confidence": 0.9150,
    "detected_artifacts": [
      "high_frequency_phase_discontinuity",
      "vocoder_spectral_smearing",
      "unnatural_formant_transition"
    ],
    "explanation": "Anti-spoofing model detected synthetic vocoder acoustic artifacts and phase discontinuities."
  },
  "speaker_verification": {
    "claimed_speaker_id": "SPK-4401",
    "enrolled_profile_available": true,
    "cosine_similarity": 0.2184,
    "verification_threshold": 0.6500,
    "is_match": false,
    "confidence": 0.8840
  },
  "prosody_features": {
    "f0_mean_hz": 128.4,
    "f0_variance": 4.12,
    "pitch_stability_score": 0.96,
    "jitter_local": 0.0482,
    "shimmer_local": 0.0914,
    "speaking_rate_syllables_per_sec": 4.8,
    "unnatural_pause_count": 0,
    "energy_dynamic_range_db": 18.4,
    "prosody_anomaly_score": 0.7850
  },
  "spectral_features": {
    "spectral_centroid_hz": 1845.2,
    "spectral_rolloff_hz": 3420.0,
    "spectral_flux": 0.142,
    "zero_crossing_rate": 0.082,
    "hf_energy_ratio_above_4khz": 0.284,
    "mfcc_distance_from_baseline": 2.14
  },
  "calibration_and_quality": {
    "vad_speech_present": true,
    "speech_duration_ratio": 0.92,
    "snr_db": 22.4,
    "clipping_rate": 0.000,
    "quality_pass": true
  },
  "model_metadata": {
    "deepfake_model_name": "SELECTED_PRETRAINED_ANTISPOOF_MODEL",
    "speaker_model_name": "ECAPA-TDNN-192",
    "dsp_engine": "Scipy-Spectral-v2",
    "execution_target": "CPU_INT8_OR_FLOAT32"
  }
}
```

---

## 3. Core Capabilities & Mathematical Formulations

### 3.1 Deepfake Detection Model Abstraction
*   **Model Identifier:** `SELECTED_PRETRAINED_ANTISPOOF_MODEL`
*   **Role:** The implementation phase will benchmark candidate speech anti-spoofing checkpoints (e.g. AASIST, RawNet2, SSL-based anti-spoof architectures) and integrate the best-performing, CPU-viable checkpoint.
*   **Interface Contract:** Model is accessed through an abstract adapter interface `AntiSpoofModelAdapter.predict(pcm_array) -> (score, confidence, artifacts)` to ensure zero upstream architectural impact if model checkpoints are upgraded.

### 3.2 Deepfake Confidence Bands
Calibrated probability mapping prevents binary overclaiming:
*   `high`: $\text{Probability} \ge 0.85$ (Acoustic and spectral synthesis signatures definitive)
*   `medium`: $0.60 \le \text{Probability} < 0.85$ (Definite synthetic artifacts present)
*   `uncertain`: $0.40 \le \text{Probability} < 0.60$ (Acoustic ambiguity or low SNR)
*   `low`: $\text{Probability} < 0.40$ (Natural human speech characteristics)

### 3.3 Speaker Verification Formulation
Speaker verification measures acoustic similarity against an enrolled biometric voiceprint:
$$\text{CosineSimilarity}(\mathbf{u}, \mathbf{v}) = \frac{\mathbf{u} \cdot \mathbf{v}}{\|\mathbf{u}\| \|\mathbf{v}\|}$$
*   **Match Threshold ($\theta$):** Default $0.65$ (Configurable in Policy Engine).
*   **Privacy Rule:** Raw embedding vectors $\mathbf{u}$ and $\mathbf{v}$ are processed only within secure RAM memory buffers and are omitted from telemetry contracts.

### 3.4 Prosodic & Spectral Feature Extraction (Auxiliary Signals)
*Note: Neither prosodic nor spectral features are standalone deepfake detectors; they serve as corroborating indicators within the multi-signal risk fusion engine.*

*   **Prosodic Anomaly Indicator:**
    $$\text{Anomaly}_{\text{prosody}} = w_1 \cdot \text{Flatness}(F_0) + w_2 \cdot \text{Jitter} + w_3 \cdot \text{Shimmer}$$
    Synthetic speech often exhibits unnaturally flat pitch trajectories or abnormal micro-jitter at vocoder synthesis boundaries.
*   **Spectral Features:**
    *   **Spectral Centroid:** Center of mass of the frequency spectrum ($f_c = \frac{\sum f \cdot S(f)}{\sum S(f)}$).
    *   **Spectral Rolloff:** Frequency below which $85\%$ of spectral energy resides.
    *   **High-Frequency Energy Ratio:** Ratio of energy $>4\text{kHz}$ indicating unnatural vocoder cutoff or high-frequency hiss.
