# Parakh Voice v2.0: Implementation Plan & Migration Roadmap

**Document Version:** 3.0.0-FROZEN (Validated by Lead Engineer)  
**Target:** SIH 2026 Real-Time Voice Cloning Impersonation Detection & Prevention Prototype

---

## 1. Priority Categorization (P0 / P1 / P2)

### P0: Absolutely Required for Demo (Minimum Viable Live Pipeline)
*   **Audio Ingestion:** Browser microphone capture via `AudioWorklet` streaming 500ms PCM frames (`pcm_s16le`, 16kHz mono) over WebSocket.
*   **Gateway Buffer & Normalization:** Conversion of `int16` bytes to normalized `float32 [-1.0, 1.0]` array with a rolling analysis window (1.0s – 3.0s with 500ms hop).
*   **Deepfake Detection Inference:** Benchmark available pretrained anti-spoofing checkpoints and integrate `SELECTED_PRETRAINED_ANTISPOOF_MODEL` through a decoupled model adapter.
*   **Acoustic & Spectral Analysis:** Core DSP feature extraction (FFT spectral centroid, spectral rolloff, high-frequency energy ratio).
*   **Voice-First Risk Engine:** Refactor `RiskEngine` to fuse deepfake score (0.35), speaker mismatch (0.30), urgency (0.20), and acoustic anomalies (0.15).
*   **Live Interactive Demo UI:** Interactive browser interface displaying live audio waveforms, instant risk gauges, feature breakdowns, and warning banners with $<1.0\text{s}$ update latency.
*   **Zero Raw-Audio Retention:** Enforce ephemeral in-memory processing with explicit chunk deallocation after window analysis.

### P1: Important (Forensics, Biometric Verification & Enterprise Security)
*   **Speaker Verification Engine:** Genuine reference enrollment (`POST /api/voice/enroll`), biometric vector embedding extraction (ECAPA-TDNN), and real-time cosine similarity matching against claimed identity.
*   **Biometric Safeguards:** Enforce consent recording, status tracking, and revocation/deletion endpoints (`DELETE /api/voice/enroll/{speaker_id}`).
*   **Prosody Intelligence:** Calculate pitch stability ($F_0$), micro-jitter, micro-shimmer, and speaking pace.
*   **MongoDB Persistence:** Replace flat files with MongoDB collections (`sessions`, `speakers`, `speaker_profiles`, `voice_analysis`, `risk_events`, `alerts`, `audit_events`, `policies`).
*   **Intervention & Verification Workflow:** Real-time WebSocket warning frames, step-up challenge modal (OTP/callback), and operator override handling.
*   **Cryptographic Assurance:** SHA-256 hash-chained tamper-evident audit ledger and HMAC-SHA256 signed external security alert webhooks.
*   **Comprehensive Testing:** Pytest unit test suites for DSP, anti-spoofing, speaker verification, and streaming resilience.

### P2: Polish & Extended Capabilities (Post-Demo Enhancements)
*   **Server-Side ASR:** Continuous streaming transcription (e.g. Whisper / Vosk) for deep conversational context enrichment.
*   **Indian Language/Accent Adaptation:** Acoustic calibration for regional Indian accents and multilingual speech.
*   **Telecom / PBX Adapters:** SIP / VoIP mock trunk gateway integration.
*   **Model Optimization:** Quantization (ONNX Runtime / INT8) to reduce CPU inference latency.
*   **Formal Incident Report Export:** PDF generation for pre-filled 1930 Cybercrime complaint dossiers.

---

## 2. Step-by-Step Implementation Sequence

```
Phase 1: Dependencies, Data Contracts & Model Benchmarking
  │ 1.1 Update backend/requirements.txt (torch, torchaudio, scipy, websockets, motor)
  │ 1.2 Update backend/app/schemas.py (Session, Streaming, AudioPayload, Risk models)
  │ 1.3 Benchmark candidate pretrained speech anti-spoofing checkpoints on prototype CPU
  ▼
Phase 2: Audio DSP & Core Voice Intelligence
  │ 2.1 Implement backend/app/dsp_features.py (VAD, 16kHz normalization, spectral FFT, jitter/shimmer)
  │ 2.2 Rebuild backend/app/voice_analysis.py (Pluggable SELECTED_PRETRAINED_ANTISPOOF_MODEL adapter)
  │ 2.3 Implement backend/app/speaker_auth.py (ECAPA embedding extraction, cosine similarity, biometric consent)
  ▼
Phase 3: Live Audio Gateway & Risk Fusion
  │ 3.1 Refactor backend/app/risk_engine.py (Voice-first fusion, threat quadrant classification)
  │ 3.2 Implement WebSocket streaming route in backend/app/main.py (/ws/audio/stream/{session_id})
  │ 3.3 Implement Session and Speaker Management REST routes in backend/app/main.py
  ▼
Phase 4: Persistence, Cryptographic Security & Intervention
  │ 4.1 Refactor backend/app/evidence_store.py & bank_alert.py for session integration
  │ 4.2 Connect MongoDB collections and TTL auto-cleanup indices
  ▼
Phase 5: Frontend Real-Time Stream Interface
  │ 5.1 Implement AudioWorklet microphone capture in backend/app/static/js/simulator.js
  │ 5.2 Retool backend/app/static/index.html to Live Voice Security & Call Intercept Station
  │ 5.3 Connect backend/app/static/js/dashboard.js to real-time session telemetry stream
  ▼
Phase 6: Testing, Benchmark Harness & Validation
  │ 6.1 Generate synthetic audio attack vectors in backend/app/synthetic_data.py
  │ 6.2 Execute unit test suite (test_voice.py, test_stream.py, test_api.py)
  │ 6.3 Run backend/evaluate.py benchmark verifying ~1.0s end-to-end update latency
```

---

## 3. Exact File-by-File Execution Order

| Step | Target File | Action | Owner | Purpose |
| :---: | :--- | :---: | :---: | :--- |
| **1** | `backend/requirements.txt` | Modify | Gemini Pro | Add `numpy`, `scipy`, `websockets`, `motor`, `torch`/`torchaudio`. |
| **2** | `backend/app/schemas.py` | Modify | Gemini Pro | Define `AudioAnalysisWindow`, `SessionStartRequest`, `RiskFrameResponse`. |
| **3** | `backend/app/dsp_features.py` | Create | Gemini Pro | Implement normalization, VAD, spectral centroid, rolloff, pitch/jitter math. |
| **4** | `backend/app/voice_analysis.py` | Modify | Gemini Pro | Implement `SELECTED_PRETRAINED_ANTISPOOF_MODEL` adapter and spectral heuristics. |
| **5** | `backend/app/speaker_auth.py` | Create | Gemini Pro | Implement speaker enrollment, ECAPA embedding extraction, and cosine matching. |
| **6** | `backend/app/risk_engine.py` | Modify | Gemini Pro | Implement voice-first multi-signal fusion and four-threat classification. |
| **7** | `backend/app/main.py` | Modify | Gemini Pro | Add `/ws/audio/stream/{session_id}`, `/api/session/start`, `/api/voice/enroll`. |
| **8** | `backend/app/evidence_store.py` | Modify | Claude Sonnet / Gemini Pro | Update SHA-256 hash-chain formatting for voice session security events. |
| **9** | `backend/app/bank_alert.py` | Modify | Claude Sonnet / Gemini Pro | Update HMAC alert schemas for voice clone events. |
| **10** | `backend/app/static/js/simulator.js` | Modify | Gemini Pro | Build `AudioWorklet` processor streaming 500ms PCM chunks over WebSocket. |
| **11** | `backend/app/static/index.html` | Modify | Gemini Pro | Adapt UI to Live Call Intercept and Impersonation Monitor. |
| **12** | `backend/app/static/js/dashboard.js` | Modify | Gemini Pro | Feed real-time telemetry, charts, and intervention alerts from WebSocket/REST. |
| **13** | `backend/app/synthetic_data.py` | Modify | Gemini Flash | Generate synthetic audio test vectors (clean vs synthetic vs pitch-shifted). |
| **14** | `backend/tests/test_voice.py` | Create | Gemini Flash | Unit tests for DSP metrics, anti-spoofing predictions, and speaker matching. |
| **15** | `backend/tests/test_stream.py` | Create | Gemini Flash | WebSocket client frame streaming integration tests. |
| **16** | `backend/evaluate.py` | Modify | Gemini Flash | Benchmark end-to-end detection precision, recall, and frame latency. |
