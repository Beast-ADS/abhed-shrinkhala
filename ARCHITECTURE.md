# System Architecture: Parakh Voice-Security Engine (SIH 2026)

**Document Version:** 3.0.0-FROZEN (Validated by Lead Engineer)  
**Target Problem Statement:** AI-Powered Real-Time Detection and Prevention of Voice Cloning Impersonation Attacks (SIH 2026)  
**Core Architecture Principle:** *Real-time voice-security engine built on top of Parakh's proven risk fusion, intervention policy, cryptographic audit trail, and secure alerting foundation.*

---

## 1. System Overview & Evolution

Parakh Voice v2.0 evolves the transactional UPI fraud prototype (Parakh.ai v1.0) into a stream-capable, real-time voice security and impersonation prevention platform. 

The system operates on an asymmetric threat model:
*   **Deepfake Detection** determines whether speech exhibits acoustic and spectral signatures of AI generation/synthesis.
*   **Speaker Verification** determines whether the caller's acoustic voiceprint matches a claimed enrolled identity.
*   **Risk Engine** fuses deepfake confidence, identity match, prosodic stability, and contextual signals into an explainable, continuous Impersonation Risk Score with proportionate intervention enforcement.

```
====================================================================================================
CURRENT ARCHITECTURE (Parakh.ai v1.0 - Payment/Txn Centric)
====================================================================================================
  [ Client Simulator ] 
         │ (HTTP POST /api/score - Simulated JSON Payload)
         ▼
  ┌─────────────────────────────────────────────────────────────┐
  │ FastAPI Backend (Synchronous REST)                          │
  │  ├── NLP Urgency Detector (Text Regex)                      │
  │  ├── Conversation Classifier (Rule/LLM on Transcript)       │
  │  ├── Voice Analysis (DUMMY: Maps input float to band)       │
  │  └── Risk Engine (Weighted sum of 8 UPI/Txn signals)        │
  └──────────────────────────────┬──────────────────────────────┘
                                 │
         ┌───────────────────────┼───────────────────────┐
         ▼                       ▼                       ▼
  [ transactions.json ]   [ evidence_chain.json ]  [ Bank Alerts (HMAC) ]

====================================================================================================
TARGET ARCHITECTURE (Parakh Voice v2.0 - Real-Time Voice Intelligence Engine)
====================================================================================================
  [ Audio Sources: Browser Mic (AudioWorklet) / Telecom Stream / Audio Test Harness ]
         │ (Binary PCM 16kHz Little-Endian, 500ms frames over WebSocket)
         ▼
  ┌─────────────────────────────────────────────────────────────────────────────────────────────┐
  │ MODULE 1: Live Audio Gateway & Buffer Manager                                               │
  │  ├── WebSocket Ingestion (500ms transport chunks)                                          │
  │  ├── Format Conversion: int16 PCM -> float32 [-1.0, 1.0] 16kHz mono array                   │
  │  ├── Ephemeral Rolling Window Buffer (Configurable 1.0s – 3.0s with 500ms hop)              │
  │  └── Voice Activity Detection (VAD) & Energy Gate                                           │
  └──────────────────────────────┬──────────────────────────────────────────────────────────────┘
                                 │ Rolling Audio Windows (1.0s – 3.0s float32 arrays in RAM)
         ┌───────────────────────┴──────────────────────────────────────┐
         ▼                                                              ▼
  ┌──────────────────────────────────────────────┐ ┌────────────────────────────────────────────┐
  │ MODULE 2: Deepfake & Anti-Spoofing Layer     │ │ MODULE 3: Speaker Verification & Acoustics │
  │  ├── Pretrained Anti-Spoofing Adapter        │ │  ├── Sensitive Biometric Profile Access    │
  │      (SELECTED_PRETRAINED_ANTISPOOF_MODEL)   │ │  ├── Voiceprint Embedding (e.g. ECAPA-TDNN)│
  │  ├── Spectral Feature Extraction (FFT/HF)    │ │  ├── Cosine Similarity vs. Enrolled Vector │
  │  └── Synthetic Artifact Scoring              │ │  └── Prosody Analysis (Pitch, Jitter, Shm) │
  └──────────────────────┬───────────────────────┘ └────────────────────┬───────────────────────┘
                         │ Deepfake Metrics                             │ Speaker & Prosody Metrics
                         └──────────────────────┬───────────────────────┘
                                                │
                                                ▼
  ┌─────────────────────────────────────────────────────────────────────────────────────────────┐
  │ MODULE 4: Multi-Signal Risk Engine & Fusion Layer                                           │
  │  ├── Threat Categorization (Synthetic Voice vs. Human Impersonator vs. Clone vs. Genuine)   │
  │  ├── Configurable Policy Weights (Deepfake 0.35, Speaker 0.30, Urgency 0.20, Prosody 0.15)  │
  │  ├── Real-time Score Generation (0 - 100) & Explainable Factor Breakdown                    │
  │  └── Proportionate Decision Logic (Monitor -> Warn -> Step-Up Verify -> Terminate)          │
  └──────────────────────────────┬──────────────────────────────────────────────────────────────┘
                                 │
         ┌───────────────────────┴──────────────────────────────────────┐
         ▼                                                              ▼
  ┌──────────────────────────────────────────────┐ ┌────────────────────────────────────────────┐
  │ MODULE 5: Intervention & Security Engine     │ │ MODULE 6: API, Storage & Integrations      │
  │  ├── Real-Time In-Call Warning Frames (WS)   │ │  ├── MongoDB Persistence (Sessions/Metrics)│
  │  ├── Step-Up Verification Challenge (OTP/CB) │ │  ├── SHA-256 Tamper-Evident Evidence Chain │
  │  └── HMAC-SHA256 Signed Enterprise Alerts    │ │  ├── Biometric Consent & Revocation API    │
  │                                              │ │  └── Zero Raw-Audio Persistence Enforcement│
  └──────────────────────────────────────────────┘ └────────────────────────────────────────────┘
```

---

## 2. End-to-End Latency & Performance Model

The prototype is engineered for **near-real-time user-visible updates**:

*   **Primary Demonstration Target:** Near-real-time user-visible telemetry and alert updates.
*   **Engineering Target (End-to-End):** Approximately $< 1.0\text{ second}$ total round-trip time from audio spoken in browser to updated risk score on UI.
*   **Individual Component Optimization Target:** $< 100\text{ms}$ execution for lightweight DSP algorithms and feature extractors where practical.
*   **Model Execution Budget:** 150ms – 400ms per rolling inference window on commodity CPU, decoupled from frame ingestion via asynchronous non-blocking task workers.

---

## 3. Four-Quadrant Threat Disambiguation Matrix

The system strictly decouples acoustic deepfake detection from speaker verification. A speaker mismatch is **not** treated as proof of an AI clone.

| Scenario | Deepfake Detection (`is_synthetic`) | Speaker Match (`is_match`) | Threat Classification | System Action |
| :--- | :---: | :---: | :--- | :--- |
| **A. Cloned Target Attack** | **True** (High) | **False** (Low) | **Synthetic Voice + Identity Mismatch** (High Risk Impersonation) | Trigger High Alert, Step-Up OTP Challenge, Dispatch HMAC Bank Alert |
| **B. Human Impersonator** | **False** (Low) | **False** (Low) | **Human Impersonation / Social Engineering** | Warn of Unverified Caller Identity, Enforce Verification Policy |
| **C. Generic AI Voice** | **True** (High) | N/A (Unenrolled) | **Synthetic Bot / Automated Attack** | Flag AI-Generated Caller, Apply Conversational Safety Controls |
| **D. Genuine Enrolled User** | **False** (Low) | **True** (High) | **Genuine Verified Speaker** | Low Risk, Allow Call/Transaction without Unnecessary Friction |

---

## 4. Detailed Module Responsibilities & Conversion Boundaries

### Module 1: Live Audio Gateway & Buffer Manager
*   **Responsibilities:** 
    *   Accepts raw binary WebSocket frames (500ms, 16kHz mono, signed 16-bit little-endian PCM = 8,000 samples / 16,000 bytes per chunk).
    *   **Conversion Boundary:** Module 1 exclusively owns the transformation of raw `int16` bytes into normalized `float32` arrays in the range $[-1.0, 1.0]$.
    *   Maintains an in-memory ring buffer representing configurable rolling analysis windows (default: 1.0s to 3.0s window with 500ms hop).
    *   Performs Voice Activity Detection (VAD) and energy gating to discard silence.
    *   Manages WebSocket client connections and session heartbeats.
*   **Privacy Contract:** Raw audio is stored **only** in ephemeral RAM ring buffers and is explicitly discarded after rolling window feature extraction.

### Module 2: Deepfake & Anti-Spoofing Detection Layer
*   **Responsibilities:**
    *   Wraps the anti-spoofing model backbone using a standardized adapter interface (`SELECTED_PRETRAINED_ANTISPOOF_MODEL`).
    *   Extracts spectral features: Fast Fourier Transform (FFT), Spectral Centroid, Spectral Rolloff, Spectral Flux, Zero-Crossing Rate, and High-Frequency Energy Ratios.
    *   Produces `deepfake_score` ($0.0 - 1.0$), confidence bands (`low`, `uncertain`, `medium`, `high`), and a list of detected synthetic artifacts.
*   **Model Abstraction:** Designed as a pluggable adapter so any verified pretrained checkpoint can be swapped without touching upstream gateways or downstream risk fusion.

### Module 3: Speaker Verification & Acoustic Layer
*   **Responsibilities:**
    *   Manages speaker voiceprint verification using pre-extracted vector embeddings (e.g. 192-dimensional ECAPA-TDNN).
    *   Computes Cosine Similarity between live rolling window embeddings and genuine enrolled reference vectors.
    *   Computes prosodic stability metrics: Fundamental Frequency ($F_0$ pitch), Pitch Variance, Jitter (micro-frequency perturbations), Shimmer (micro-amplitude perturbations), Speaking Rate, and Unnatural Pause counts.
*   **Biometric Safeguards:** Speaker embeddings are classified as sensitive biometric data. The module provides enrollment, validation, access control, and revocation/deletion endpoints.

### Module 4: Multi-Signal Risk Engine & Fusion Layer
*   **Responsibilities:**
    *   Fuses inputs from Module 2 (Deepfake), Module 3 (Speaker & Prosody), and optional contextual metadata (urgency cues, call context) into an explainable Impersonation Risk Score ($0 - 100$).
    *   Calculates per-signal contribution breakdowns with textual human-readable justifications.
    *   Applies runtime policy thresholds to determine risk levels (`low`, `medium`, `high`, `critical`) and actionable intervention states (`allow`, `monitor`, `warn`, `step_up_verify`, `terminate`).
*   **Configurable Prototype Defaults:** Deepfake (0.35), Speaker Mismatch (0.30), Urgency/Context (0.20), Prosody/Acoustic (0.15). All weights are dynamically tunable via the Policy Engine.

### Module 5: Intervention & Security Engine
*   **Responsibilities:**
    *   Dispatches real-time warning and telemetry frames to active WebSocket clients.
    *   Coordinates secondary step-up verification workflows (OTP challenge, out-of-band callback).
    *   Generates HMAC-SHA256 signed external security alerts for bank fraud desks and enterprise SOC webhooks.
    *   Appends every risk decision, override, and verification event to an immutable SHA-256 hash chain.

### Module 6: API, Storage & Integrations
*   **Responsibilities:**
    *   Exposes clean REST APIs for session management, speaker enrollment/revocation, policy configuration, and telemetry querying.
    *   Persists operational data in MongoDB collections (`sessions`, `speakers`, `speaker_profiles`, `voice_analysis`, `risk_events`, `alerts`, `audit_events`, `policies`).
    *   Maintains backward compatibility with legacy Parakh audit and dashboard inspection tools.

---

## 5. End-to-End Stream Sequence

```mermaid
sequenceDiagram
    autonumber
    actor User as User / Caller
    participant Browser as Browser Client (AudioWorklet)
    participant GW as Module 1: Live Audio Gateway
    participant DF as Module 2: Deepfake Model Adapter
    participant SV as Module 3: Speaker & Prosody
    participant RF as Module 4: Risk Fusion Engine
    participant INT as Module 5: Intervention Engine
    participant DB as Module 6: MongoDB & Audit Ledger

    User->>Browser: Initiates Live Call
    Browser->>GW: WS Connect /ws/audio/stream/{session_id}
    GW->>DB: Fetch Session & Enrolled Speaker Embedding (RAM only)

    loop Stream Loop (Every 500ms Frame)
        Browser->>GW: 500ms PCM Chunk (16kHz, int16, 16KB)
        GW->>GW: Convert int16 -> float32 [-1, 1], Append to Rolling Buffer
        
        opt Rolling Window Ready (1.0s - 3.0s audio available)
            par Deepfake Detection
                GW->>DF: Forward Rolling Window float32 array
                DF->>DF: Run SELECTED_PRETRAINED_ANTISPOOF_MODEL + Spectral FFT
                DF-->>RF: deepfake_score, confidence, synthetic_artifacts
            and Speaker Verification & Prosody
                GW->>SV: Forward Rolling Window float32 array + Reference Embedding
                SV->>SV: Compute Live Embedding + Cosine Sim + Pitch/Jitter/Shimmer
                SV-->>RF: speaker_match_score, prosody_anomaly_score
            end

            RF->>RF: Evaluate Multi-Signal Risk Score (0 - 100) & Determine Tier
            
            alt Risk Exceeds Threshold (e.g. Score >= 75)
                RF->>INT: Trigger Intervention Event
                INT->>Browser: Push High-Priority Warning Frame (WS)
                INT->>DB: Append SHA-256 Audit Event & Save Risk Snapshot
                INT->>DB: Dispatch HMAC-Signed Bank Alert
            else Normal / Low Risk
                RF->>INT: Telemetry Update
                INT->>Browser: Push Telemetry Frame (WS)
                INT->>DB: Save Voice Analysis Metrics (TTL)
            end
        end
        
        GW->>GW: Evict Aged Chunks from RAM (Zero Disk Retention)
    end
```
