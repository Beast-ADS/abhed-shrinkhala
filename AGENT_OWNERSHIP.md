# Multi-Agent Team Ownership & Engineering Responsibilities

**Project:** Parakh Voice v2.0 (SIH 2026 Prototype)  
**Document Version:** 3.0.0-FROZEN (Validated by Lead Engineer)  
**Primary Execution Model:** Gemini 3.1 Pro (Lead & System Builder) with specialist agent review and support.

---

## 1. Role Matrix & Responsibilities

```
┌─────────────────────────────────────────────────────────────────────────────┐
│ Gemini 3.1 Pro (Lead Engineer & Primary Builder)                            │
│ • System Architecture, Integration, & Final Technical Decisions             │
│ • FastAPI Backend Routing & WebSocket Streaming Gateway                     │
│ • Multi-Signal Risk Engine & Intervention Orchestration                     │
│ • Audio DSP & Voice Anti-Spoofing Implementation                            │
└──────────────────────┬──────────────────────────────────────────────────────┘
                       │
       ┌───────────────┴───────────────────────────────┐
       ▼                                               ▼
┌──────────────────────────────────────────┐ ┌──────────────────────────────────────────┐
│ Gemini Flash (Support & Test Engineer)   │ │ Claude Sonnet (Security & SIH Reviewer)  │
│ • Synthetic Attack Audio Fixtures        │ │ • Independent Security & Cryptographic   │
│ • Pytest Suites & Stream Stress Tests    │ │   Integrity Review (SHA-256 / HMAC)      │
│ • Latency & Accuracy Benchmark Harness   │ │ • Biometric Privacy Compliance Review    │
└──────────────────────────────────────────┘ └──────────────────────────────────────────┘
                       │
                       ▼
┌─────────────────────────────────────────────────────────────────────────────┐
│ Claude Opus (Specialist Consultation)                                       │
│ • Advisory consultation for edge-case audio DSP & spectral math challenges  │
│ • (Not a permanent production-code owner)                                   │
└─────────────────────────────────────────────────────────────────────────────┘
```

---

## 2. Granular Component & File Ownership

### 2.1 Gemini 3.1 Pro (Lead & Primary Builder)
*Responsible for core architectural integrity, all production backend Python implementation, WebSocket audio streaming, frontend integration, and model integration.*

*   **Primary Files Owned:**
    *   `backend/app/main.py` — Application entrypoint, WebSocket gateway (`/ws/audio/stream/{session_id}`), session routing.
    *   `backend/app/schemas.py` — Pydantic models for sessions, stream telemetry, and audio payloads.
    *   `backend/app/config.py` — System policy configuration, risk thresholds, and multilingual messages.
    *   `backend/app/risk_engine.py` — Multi-signal fusion logic, explainable contribution math, threat categorization.
    *   `backend/app/voice_analysis.py` — Pretrained anti-spoofing model adapter and inference execution.
    *   `backend/app/speaker_auth.py` — Speaker biometric enrollment, vector extraction, and cosine matching.
    *   `backend/app/dsp_features.py` — 16kHz audio normalization, VAD, spectral features, and prosody math.
    *   `backend/app/static/js/simulator.js` — Browser `AudioWorklet` microphone streaming & interactive UI.
    *   `backend/app/static/js/dashboard.js` — Real-time telemetry, charts, and intervention queue feeds.
    *   `backend/app/static/index.html` & `dashboard.html` — User interfaces.

### 2.2 Gemini Flash (Support & Test Engineer)
*Responsible for test harness, offline benchmark scripts, synthetic attack audio datasets, and continuous evaluation.*

*   **Primary Files Owned:**
    *   `backend/evaluate.py` — Evaluation harness (precision, recall, F1, latency benchmarks).
    *   `backend/app/synthetic_data.py` — Synthetic audio scenario generator and spoof attack fixtures.
    *   `backend/tests/test_api.py` — REST API integration tests.
    *   `backend/tests/test_voice.py` — Unit tests for acoustic extraction and anti-spoofing thresholds.
    *   `backend/tests/test_stream.py` — WebSocket connection and streaming stress tests.
    *   `scripts/build-frontend.mjs` — Build automation.

### 2.3 Claude Sonnet (Security & SIH Reviewer)
*Responsible for independent cryptographic validation, biometric privacy auditing, and SIH compliance checks.*

*   **Review Scope & Conditional File Ownership:**
    *   `backend/app/evidence_store.py` — SHA-256 hash-chain verification and tamper resilience review.
    *   `backend/app/bank_alert.py` — HMAC-SHA256 signature verification review.
    *   `DATABASE_SCHEMA.md` — Biometric data minimization, consent enforcement, and zero raw-audio retention auditing.
    *   `API_CONTRACTS.md` — API consistency and error handling validation.

### 2.4 Claude Opus (Specialist Consultation)
*Advisory role for complex audio DSP algorithms, loss functions, and spectral mathematical formulations if unexpected acoustic anomalies arise during implementation.*

---

## 3. Engineering Review & Validation Rules

1. **Audio Gateway Boundary:** Module 1 exclusively owns the `int16` $\rightarrow$ `float32 [-1, 1]` conversion and rolling buffer windowing. Downstream modules must always receive standard float32 16kHz arrays.
2. **Biometric Privacy Safeguard:** Speaker embedding vectors must never be returned in public API responses.
3. **Cryptographic Immutability:** Any change to risk decision payloads must verify against `evidence_store.py` tamper checks.
4. **Performance Gate:** Every pull request/iteration must pass `evaluate.py` demonstrating an end-to-end user-visible update cycle within $\sim 1.0\text{ second}$.
