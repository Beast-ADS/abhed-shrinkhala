# Parakh Voice: API & WebSocket Interface Specifications

**Document Version:** 3.0.0-FROZEN (Validated by Lead Engineer)  
**Protocol:** HTTP/1.1, WebSocket (WSS), JSON, Binary PCM (`pcm_s16le`)  
**Base REST URL:** `http://localhost:8000`  
**Streaming WebSocket URL:** `ws://localhost:8000/ws/audio/stream/{session_id}`

---

## 1. Authentication & Security Headers

*   **API Key (Enterprise/Banking):** `X-API-Key: <enterprise_token>`
*   **HMAC Signature Header (Outbound Alerts):** `X-Parakh-Signature: <hex_digest_sha256>`
*   **Timestamp Header (Replay Protection):** `X-Parakh-Timestamp: <iso_8601_utc_string>`

---

## 2. Session Management Endpoints

### 2.1 Start Audio Assessment Session
Initializes an active voice monitoring session with telecom/enterprise context, caller metadata, and claimed speaker identity.

*   **Method / Route:** `POST /api/session/start`
*   **Content-Type:** `application/json`

#### Request Body
```json
{
  "caller_id": "+919876543210",
  "callee_id": "USR-8821",
  "claimed_speaker_id": "SPK-4401",
  "channel": "telecom_voip",
  "context": {
    "organization": "HDFC_BANK_DESK",
    "call_intent": "high_value_wire_authorization",
    "device_trust_score": 0.85,
    "location_country": "IN",
    "ip_address": "103.21.244.2"
  },
  "policy_profile": "strict_banking"
}
```

#### Response Body (`201 Created`)
```json
{
  "session_id": "SES-98A4F102CD",
  "status": "initialized",
  "ws_stream_url": "ws://localhost:8000/ws/audio/stream/SES-98A4F102CD",
  "claimed_speaker_enrolled": true,
  "created_at": "2026-08-27T00:15:00.000Z",
  "audio_spec": {
    "sample_rate_hz": 16000,
    "channels": 1,
    "chunk_duration_ms": 500,
    "format": "pcm_s16le",
    "bytes_per_chunk": 16000
  }
}
```

---

### 2.2 Get Real-Time Session Risk Snapshot
Polls the latest aggregated multi-signal risk score, deepfake probability, speaker verification status, and explainable feature contributions.

*   **Method / Route:** `GET /api/session/{session_id}/risk`

#### Response Body (`200 OK`)
```json
{
  "session_id": "SES-98A4F102CD",
  "timestamp": "2026-08-27T00:15:32.450Z",
  "status": "active",
  "duration_seconds": 32.4,
  "risk_score": 88.5,
  "risk_level": "critical",
  "threat_classification": "SYNTHETIC_VOICE_IDENTITY_MISMATCH",
  "action_recommended": "step_up_verify",
  "metrics": {
    "deepfake_probability": 0.94,
    "deepfake_confidence": 0.91,
    "is_synthetic": true,
    "speaker_match_score": 0.22,
    "speaker_verified": false,
    "prosody_anomaly_score": 0.78,
    "urgency_score": 0.85
  },
  "feature_breakdown": [
    {
      "name": "deepfake_acoustic_artifacts",
      "value": 0.94,
      "weight": 0.35,
      "contribution": 32.9,
      "reason": "Synthetic spectral distortion and vocoder artifacts detected by anti-spoofing model."
    },
    {
      "name": "speaker_voiceprint_mismatch",
      "value": 0.78,
      "weight": 0.30,
      "contribution": 23.4,
      "reason": "Voiceprint deviates substantially from enrolled historical sample (Cosine match: 0.22 vs threshold 0.65)."
    },
    {
      "name": "conversational_coercion",
      "value": 0.85,
      "weight": 0.20,
      "contribution": 17.0,
      "reason": "Coercive urgency keywords ('digital arrest', 'transfer immediately') detected."
    },
    {
      "name": "prosodic_inflection_anomaly",
      "value": 0.78,
      "weight": 0.15,
      "contribution": 11.7,
      "reason": "Unnatural pitch trajectory flatness and abnormal micro-jitter."
    }
  ],
  "active_warnings": [
    "Possible AI-generated / cloned voice detected",
    "Speaker voice does not match claimed identity SPK-4401",
    "High conversational coercion detected"
  ],
  "interventions_triggered": [
    "in_call_warning_banner",
    "hmac_bank_alert_sent"
  ]
}
```

---

## 3. Speaker Biometric Management Endpoints

> **Biometric Privacy Safeguard:** Speaker embeddings are sensitive biometric identifiers. Public APIs return enrollment status, verification similarity scores, and sample quality metadata only. Raw multi-dimensional vector embeddings are strictly encapsulated within backend security stores and never returned in external responses.

### 3.1 Enroll Historical Voiceprint Sample
Uploads reference audio to extract and store acoustic voiceprint embeddings for zero-shot speaker verification.

*   **Method / Route:** `POST /api/voice/enroll`
*   **Content-Type:** `multipart/form-data`

#### Form Parameters
*   `speaker_id`: `"SPK-4401"` (String, Required)
*   `speaker_name`: `"Ramesh Kumar"` (String, Required)
*   `organization_id`: `"ORG-HDFC-01"` (String, Required)
*   `consent_confirmed`: `true` (Boolean, Required — explicit consent for biometric voiceprint processing)
*   `audio_file`: Binary File (`.wav` / `.flac`, 16kHz mono recommended, minimum 5 seconds clean speech)

#### Response Body (`201 Created`)
```json
{
  "status": "enrolled",
  "speaker_id": "SPK-4401",
  "speaker_name": "Ramesh Kumar",
  "profile_id": "EMB-7719A2",
  "duration_seconds": 12.8,
  "snr_db": 24.5,
  "created_at": "2026-08-27T00:10:00.000Z",
  "privacy_notice": "Biometric embedding extracted and securely stored. Raw audio file permanently discarded from memory and disk."
}
```

---

### 3.2 Revoke / Delete Speaker Biometric Profile
Revokes and permanently removes a speaker's stored embedding profile in compliance with data privacy regulations.

*   **Method / Route:** `DELETE /api/voice/enroll/{speaker_id}`

#### Response Body (`200 OK`)
```json
{
  "status": "revoked",
  "speaker_id": "SPK-4401",
  "deleted_at": "2026-08-27T00:12:00.000Z",
  "message": "Speaker biometric voiceprint profile permanently deleted."
}
```

---

## 4. Real-Time Audio Streaming WebSocket

### 4.1 Connection & Audio Transport
*   **Endpoint:** `WS /ws/audio/stream/{session_id}`
*   **Client Standard:** Browser microphone $\rightarrow$ `AudioWorklet` $\rightarrow$ PCM frames $\rightarrow$ WebSocket.

#### Audio Stream Specification
*   **Format:** Signed 16-bit Little-Endian Linear PCM (`pcm_s16le`)
*   **Sample Rate:** 16,000 Hz (16 kHz)
*   **Channels:** 1 (Mono)
*   **Chunk Duration:** 500 ms transport chunk (8,000 samples = 16,000 bytes per frame)
*   **Analysis Model:** Gateway collects chunks into rolling analysis windows (1.0s – 3.0s window with 500ms hop) before feeding downstream models.

Clients can also transmit JSON control messages:
```json
{
  "type": "control",
  "action": "end_of_stream"
}
```

---

### 4.2 Server $\rightarrow$ Client Real-Time Telemetry & Alert Stream
Pushed asynchronously to the client upon completion of each rolling analysis window (approximately $<1.0\text{s}$ latency target):

```json
{
  "type": "telemetry_frame",
  "session_id": "SES-98A4F102CD",
  "sequence_id": 42,
  "timestamp_ms": 21000,
  "vad_active": true,
  "instant_risk_score": 89.2,
  "instant_risk_level": "critical",
  "threat_state": "SYNTHETIC_VOICE_IDENTITY_MISMATCH",
  "deepfake": {
    "score": 0.9412,
    "band": "high",
    "is_synthetic": true,
    "artifacts_detected": ["high_frequency_phase_discontinuity", "vocoder_smearing"]
  },
  "speaker": {
    "claimed_id": "SPK-4401",
    "match_score": 0.2184,
    "threshold": 0.6500,
    "verified": false
  },
  "prosody": {
    "pitch_hz": 128.4,
    "jitter": 0.048,
    "shimmer": 0.091,
    "anomaly_score": 0.785
  },
  "alert": {
    "triggered": true,
    "severity": "CRITICAL",
    "action": "step_up_verify",
    "message_en": "CRITICAL RISK: Potential voice cloning detected. Verification required.",
    "message_hi": "गंभीर जोखिम: संभावित क्लोन आवाज का पता चला। सत्यापन आवश्यक है।"
  }
}
```

---

## 5. Security, Intervention & Audit Endpoints

### 5.1 Step-Up Verification / Operator Action
Resolves an active session hold through secondary verification (OTP, trusted contact) or authorized operator override.

*   **Method / Route:** `POST /api/intervention/action`
*   **Content-Type:** `application/json`

#### Request Body
```json
{
  "session_id": "SES-98A4F102CD",
  "action": "release_with_otp",
  "verification_token": "849201",
  "operator_id": "OP-SEC-92",
  "reason": "User verified via registered secondary authentication channel"
}
```

#### Response Body (`200 OK`)
```json
{
  "session_id": "SES-98A4F102CD",
  "status": "session_verified",
  "intervention_resolved": true,
  "evidence_entry_id": "EV-992182AB",
  "timestamp": "2026-08-27T00:16:10.000Z"
}
```

---

### 5.2 Outbound HMAC-Signed Security Alert Webhook
Dispatched automatically to registered external banking or enterprise SOC endpoints when risk level exceeds policy alert thresholds.

*   **Outbound Method:** `POST`
*   **Outbound Headers:**
    *   `X-Parakh-Signature: <HMAC_SHA256_HEX>`
    *   `X-Parakh-Key-Id: bank-alert-key-prod-1`
    *   `X-Parakh-Timestamp: 2026-08-27T00:15:32.450Z`

#### Webhook Payload
```json
{
  "event_id": "ALT-449102",
  "event_type": "VOICE_CLONE_IMPERSONATION_DETECTED",
  "session_id": "SES-98A4F102CD",
  "timestamp": "2026-08-27T00:15:32.450Z",
  "caller_id": "+919876543210",
  "callee_id": "USR-8821",
  "claimed_speaker_id": "SPK-4401",
  "risk_score": 88.5,
  "risk_level": "critical",
  "summary": "High-confidence voice clone detected during live call. Deepfake score: 0.94, Speaker Match: 0.22.",
  "recommended_action": "terminate_call_and_lock_credentials"
}
```

---

### 5.3 Cryptographic Audit Trail Verification Endpoints

*   `GET /api/evidence/{session_id}` — Retrieves all SHA-256 hash chain entries for a session.
*   `GET /api/evidence/chain/verify` — Validates mathematical integrity across the entire cryptographic ledger.
*   `GET /api/alerts` — Retrieves history of HMAC-signed alerts with dynamic signature validity check.
