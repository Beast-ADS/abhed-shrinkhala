# Parakh Voice v2.0 — Team Handoff Document

**Milestone Status:** Checkpoint 3 Passed (Stable Audio & AASIST-L Deepfake Detection Milestone)  
**Date:** 2026-08-27  
**Validation:** 61 / 61 Unit & Integration Tests Passing  

---

## 1. Current Project Status

The repository has completed the audio ingestion, digital signal preprocessing, and speech deepfake detection integration phases. All components are functional, fully covered by automated regression tests, and verified through independent QA audits.

* **Architecture Baseline:** Frozen & validated.
* **Audio Input Layer:** Live microphone streaming via AudioWorklet and recording upload.
* **Preprocessing Layer:** Canonical 16 kHz mono float32 normalization, VAD, quality metrics, and spectral features.
* **Deepfake Detection:** AASIST-L ONNX model running in real-time via CPU execution provider.
* **Checkpoints:** Checkpoint 1 (Audio Input), Checkpoint 2 (Preprocessing), and Checkpoint 3 (Deepfake AI) have all **PASSED**.

---

## 2. Completed Milestones & Features

1. **Browser Audio Input:**
   * AudioWorklet processor (`static/js/audio-processor.js`) capturing 16 kHz raw PCM data.
   * Streaming transport in 500 ms chunks (8,000 samples @ 16 kHz, 16-bit PCM).
2. **Audio Gateway (`audio_gateway.py`):**
   * Session lifecycle management (`/api/session/start`, `/ws/audio/stream/{session_id}`).
   * 1,000 ms sliding analysis window (16,000 samples) with 500 ms overlap.
   * Multipart call recording upload (`/api/call/upload`) with WAV, MP3, WebM, OGG, FLAC support.
3. **Common Audio Preprocessing (`dsp_features.py`):**
   * Format conversion to canonical `float32` in range `[-1.0, 1.0]`.
   * Energy-based Voice Activity Detection (`VadMetrics`).
   * Quality assessment (`QualityMetrics`: RMS, peak amplitude, clipping rate, SNR estimate).
   * Spectral metrics (`SpectralFeatures`: centroid, rolloff, zero-crossing rate).
4. **Speech Anti-Spoofing / Deepfake AI (`voice_intelligence.py`):**
   * Pretrained AASIST-L model in ONNX format (`backend/models/aasist-l.onnx`).
   * 64,600-sample (~4.0375s) FIFO buffer fed by 500 ms streaming deltas.
   * Gated warm-up period (`detector_status = "warming_up"`) for the initial ~3.5 seconds.
   * Gated silence and low-quality skipping (`skipped_silence`, `skipped_quality`).
   * Softmax-normalized model confidence scores (`spoof_score`, `genuine_score`).
   * Exponential Moving Average (EMA) smoothing ($\alpha = 0.3$) per session.
5. **Zero Raw Audio Retention:**
   * Raw audio waveforms reside exclusively in transient memory buffers.
   * No audio frames or raw PCM arrays are persisted to disk or emitted in logs.

---

## 3. Architecture Overview

```mermaid
graph TD
    A[Browser Microphone / AudioWorklet] -->|500ms Chunks| B(WebSocket /ws/audio/stream)
    C[Uploaded Call Recording] -->|Multipart File| D(API /api/call/upload)
    B --> E[AudioGateway]
    D --> E
    E -->|Canonical 16kHz float32| F[DSP Preprocessing]
    F -->|CanonicalAudio Window| G[Voice Intelligence Layer]
    G --> H{VAD & Quality Gate}
    H -->|Silence/Poor| I[Status: skipped_silence / skipped_quality]
    H -->|Valid Speech| J[64,600-Sample Model Buffer]
    J -->|Buffer < 64,600| K[Status: warming_up]
    J -->|Buffer == 64,600| L[AASIST-L ONNX Model]
    L --> M[Logits [Spoof, Genuine]]
    M --> N[Softmax Normalization]
    N --> O[EMA Smoothing alpha=0.3]
    O --> P[DeepfakeResult Telemetry]
```

---

## 4. Environment & Dependencies

### Python Environment
* **Python Version:** `Python 3.11.x` (Recommended: Python 3.11.9)
* **OS:** Windows / Linux / macOS (Architecture: x86_64)

### Core Dependencies (`backend/requirements.txt`)
```text
fastapi==0.115.6
uvicorn[standard]==0.34.0
pydantic==2.10.4
pytest==8.3.4
httpx==0.28.1
python-multipart==0.0.20
websockets==12.0
soundfile==0.12.1
numpy==1.26.4
scipy==1.11.4
onnxruntime==1.29.0
```

---

## 5. How to Run the Project

### Start the Backend Server
```bash
# From workspace root
cd backend
python -m uvicorn app.main:app --reload --port 8000
```

### Access Applications
* **Payment Simulator:** `http://localhost:8000/static/index.html`
* **Fraud Ops Dashboard:** `http://localhost:8000/static/dashboard.html`
* **Interactive API Docs (Swagger):** `http://localhost:8000/docs`

---

## 6. How to Run Automated Tests

Execute the complete 61-test regression and integration suite:
```bash
python -m pytest backend/tests -v
```
Expected output: `61 passed in ~4.8s` with `0 failures`.

---

## 7. Current Audio & Intelligence Endpoints

| Method | Endpoint | Description |
|---|---|---|
| `POST` | `/api/session/start` | Initiates an audio streaming session and returns a session ID + WebSocket URL |
| `WS` | `/ws/audio/stream/{session_id}` | Bidirectional WebSocket stream receiving 500 ms PCM audio and emitting telemetry + deepfake predictions |
| `POST` | `/api/call/upload` | Ingests full audio recordings, computes canonical DSP features, runs deepfake inference, and returns analysis metadata |
| `GET` | `/api/health` | Health check returning API status and evidence chain verification |
| `POST` | `/api/score` | Primary 8-signal fraud risk scoring engine |
| `POST` | `/api/conversation/analyze` | Multilingual NLP / LLM conversation transcript analysis |

---

## 8. Deepfake Model Information

* **Model Name:** AASIST-L (Audio Anti-Spoofing using Integrated Spectro-Temporal Graph Attention Networks - Light)
* **Local Artifact:** `backend/models/aasist-l.onnx` (766,114 bytes, SHA256: `f43f0a638b52846f5d0e630c0a738d10e9306325945127c6f8662d559585f218`)
* **Source:** Hugging Face Hub (`SpeechAntiSpoofingBenchmarks/AASIST-L`)
* **Input:** `wav` tensor of shape `['batch', 64600]` (`float32`)
* **Output:** `logits` tensor of shape `['batch', 2]` (`float32`)
  * `Index 0`: **SPOOF** (Synthetic / Cloned Speech)
  * `Index 1`: **BONA FIDE** (Genuine Human Speech)
* **Transformation:** Softmax with numerical stabilization $\to$ normalized model confidence $[0.0, 1.0]$.
* **Smoothing:** Per-session Exponential Moving Average ($\alpha = 0.3$).
* **Measured CPU Latency:** ~133 ms per 4-second inference chunk.

---

## 9. Important Modules & Files

| Path | Purpose |
|---|---|
| `backend/app/main.py` | FastAPI application, routes, and WebSocket lifecycle |
| `backend/app/audio_gateway.py` | Audio session buffer management and window slicing |
| `backend/app/dsp_features.py` | Canonical audio normalization, VAD, quality, and spectral extraction |
| `backend/app/voice_intelligence.py` | AASIST-L model wrapper, 64.6k FIFO buffer, warm-up, and EMA |
| `backend/app/schemas.py` | Pydantic data schemas including `CanonicalAudio` and `DeepfakeResult` |
| `backend/models/aasist-l.onnx` | Validated ONNX deepfake detection model |
| `backend/app/risk_engine.py` | Explainable weighted risk engine (isolated from audio changes) |
| `backend/tests/` | Complete 61-test test suite covering all layers |

---

## 10. Known Limitations

1. **Risk Engine Decoupling:** Deepfake detection scores are emitted in telemetry and upload responses, but are not yet wired into `risk_engine.py` policy decisions.
2. **Short Upload Gating:** Uploaded audio recordings shorter than 4.0375 seconds (64,600 samples) will report `detector_status = "warming_up"` with `None` score.
3. **No Speaker Identity:** The system detects synthetic speech characteristics, but does not yet perform speaker verification or biometric comparison.

---

## 11. Security & Privacy Notes

* **Raw Audio:** Audio buffers are held strictly in memory and evicted upon session termination (`reset_session`). No `.wav` or `.raw` files are written to disk.
* **Secrets:** No API keys, database credentials, or private keys are hardcoded in the repository.
* **Model Scores:** Scores are model confidence metrics, not statistically calibrated probabilities.

---

## 12. Next Planned Development Task

```
======================================================================
NEXT DEVELOPMENT TASK:
Speaker Verification / ECAPA Model Validation & Integration
======================================================================
```

**Status Note:** AASIST-L is already integrated and independently validated. The next phase will implement speaker enrollment and biometric verification (ECAPA-TDNN) to determine caller identity.
