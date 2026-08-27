# Parakh Voice: MongoDB Database Schema & Data Models

**Document Version:** 3.0.0-FROZEN (Validated by Lead Engineer)  
**Database Engine:** MongoDB 6.0+  
**Database Name:** `parakh_voice_db`  
**Core Privacy Mandate:** STRICT ZERO RAW-AUDIO RETENTION (Telemetry, metadata, and consented biometric vector profiles only).

---

## 1. Entity-Relationship Overview

```
 ┌──────────────┐          ┌──────────────────────┐
 │   speakers   │ 1──────1 │   speaker_profiles   │ (Sensitive Biometric Vectors)
 └──────┬───────┘          └──────────────────────┘
        │ 1
        │
        │ N
 ┌──────▼───────┐ 1      N ┌──────────────────────┐
 │   sessions   ├─────────►│    voice_analysis    │ (Rolling Window Telemetry)
 └──────┬───────┘          └──────────────────────┘
        │ 1
        │
        │ N
 ┌──────▼───────┐ 1      N ┌──────────────────────┐
 │ risk_events  ├─────────►│        alerts        │ (HMAC-Signed Webhooks)
 └──────┬───────┘          └──────────────────────┘
        │ 1
        │
        │ N
 ┌──────▼───────┐          ┌──────────────────────┐
 │ audit_events │          │       policies       │ (Dynamic Runtime Rules)
 └──────────────┘          └──────────────────────┘
 (SHA-256 Chain)
```

---

## 2. Collection Schemas

### 2.1 `speakers`
Manages authorized user identities registered for voice authentication.
```json
{
  "_id": "ObjectId('66cdc100f1a23b4567890123')",
  "speaker_id": "SPK-4401",
  "full_name": "Ramesh Kumar",
  "organization_id": "ORG-HDFC-01",
  "phone_number_hash": "e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855",
  "enrollment_status": "enrolled", // "enrolled" | "revoked" | "pending"
  "enrolled_at": "2026-08-27T00:10:00.000Z",
  "updated_at": "2026-08-27T00:10:00.000Z",
  "consent_record": {
    "consent_given": true,
    "consent_purpose": "VOICE_BIOMETRIC_FRAUD_PREVENTION",
    "consent_timestamp": "2026-08-27T00:09:55.000Z",
    "ip_address": "103.21.244.2"
  }
}
```
*   **Indexes:** `{ "speaker_id": 1 }` (Unique), `{ "organization_id": 1 }`

---

### 2.2 `speaker_profiles`
Stores numerical acoustic voiceprint vector embeddings.
> **Biometric Protection:** Classified as sensitive biometric data. Accessible strictly by Module 3 (Speaker Verification). No raw audio is retained.
```json
{
  "_id": "ObjectId('66cdc100f1a23b4567890124')",
  "profile_id": "EMB-7719A2",
  "speaker_id": "SPK-4401",
  "embedding_model": "ECAPA-TDNN-192",
  "vector_dimensions": 192,
  "embedding_vector": [-0.0421, 0.1182, 0.0094, "... 192 float entries ..."],
  "baseline_prosody": {
    "f0_baseline_hz": 128.5,
    "speaking_rate_syllables_sec": 4.6
  },
  "sample_duration_seconds": 12.8,
  "sample_snr_db": 24.5,
  "status": "active", // "active" | "revoked"
  "created_at": "2026-08-27T00:10:00.000Z",
  "revoked_at": null
}
```
*   **Indexes:** `{ "speaker_id": 1 }` (Unique), `{ "profile_id": 1 }` (Unique)

---

### 2.3 `sessions`
Tracks active and completed voice assessment streams, telecom context, and risk lifecycle.
```json
{
  "_id": "ObjectId('66cdc200f1a23b4567890125')",
  "session_id": "SES-98A4F102CD",
  "caller_id": "+919876543210",
  "callee_id": "USR-8821",
  "claimed_speaker_id": "SPK-4401",
  "channel": "telecom_voip",
  "status": "active", // "initialized" | "active" | "held" | "completed" | "terminated"
  "max_risk_score": 89.2,
  "peak_risk_level": "critical",
  "threat_state": "SYNTHETIC_VOICE_IDENTITY_MISMATCH",
  "intervention_state": "step_up_pending",
  "context": {
    "organization": "HDFC_BANK_DESK",
    "call_intent": "high_value_wire_authorization",
    "device_trust_score": 0.85
  },
  "started_at": "2026-08-27T00:15:00.000Z",
  "ended_at": null,
  "total_duration_sec": 45.2,
  "total_windows_analyzed": 45
}
```
*   **Indexes:** `{ "session_id": 1 }` (Unique), `{ "status": 1 }`, `{ "started_at": -1 }`

---

### 2.4 `voice_analysis`
Time-series metrics recorded per rolling analysis window ($1.0\text{s} - 3.0\text{s}$).
```json
{
  "_id": "ObjectId('66cdc300f1a23b4567890126')",
  "session_id": "SES-98A4F102CD",
  "window_index": 42,
  "window_start_ms": 20000,
  "window_end_ms": 22000,
  "vad_active": true,
  "deepfake": {
    "score": 0.9412,
    "confidence": 0.9150,
    "band": "high",
    "is_synthetic": true,
    "artifacts": ["high_frequency_phase_discontinuity", "vocoder_smearing"]
  },
  "speaker_verification": {
    "claimed_speaker_id": "SPK-4401",
    "similarity": 0.2184,
    "verified": false
  },
  "prosody": {
    "pitch_hz": 128.4,
    "jitter": 0.0482,
    "shimmer": 0.0914,
    "anomaly_score": 0.7850
  },
  "spectral": {
    "spectral_centroid_hz": 1845.2,
    "spectral_rolloff_hz": 3420.0
  },
  "created_at": "2026-08-27T00:15:22.000Z"
}
```
*   **Indexes:** `{ "session_id": 1, "window_index": 1 }`, `{ "created_at": -1 }`
*   **TTL Index:** `{ "created_at": 1 }`, `expireAfterSeconds: 604800` (7 days auto-cleanup)

---

### 2.5 `risk_events`
Stores multi-signal risk fusion calculations, decision tiers, and explainable contributions.
```json
{
  "_id": "ObjectId('66cdc400f1a23b4567890127')",
  "event_id": "RSK-881902",
  "session_id": "SES-98A4F102CD",
  "timestamp": "2026-08-27T00:15:22.050Z",
  "risk_score": 88.5,
  "risk_level": "critical",
  "threat_state": "SYNTHETIC_VOICE_IDENTITY_MISMATCH",
  "decision_action": "step_up_verify",
  "feature_contributions": [
    {
      "name": "deepfake_acoustic_artifacts",
      "value": 0.94,
      "weight": 0.35,
      "contribution": 32.9,
      "reason": "Synthetic high-frequency spectral distortion."
    },
    {
      "name": "speaker_voiceprint_mismatch",
      "value": 0.78,
      "weight": 0.30,
      "contribution": 23.4,
      "reason": "Voiceprint mismatch against claimed SPK-4401."
    },
    {
      "name": "conversational_coercion",
      "value": 0.85,
      "weight": 0.20,
      "contribution": 17.0,
      "reason": "Coercive urgency keywords detected in stream."
    },
    {
      "name": "prosodic_inflection_anomaly",
      "value": 0.78,
      "weight": 0.15,
      "contribution": 11.7,
      "reason": "Unnatural pitch trajectory flatness."
    }
  ],
  "explanations": [
    "Possible AI-generated / cloned voice detected",
    "Speaker voice does not match enrolled profile"
  ]
}
```
*   **Indexes:** `{ "session_id": 1 }`, `{ "risk_level": 1 }`, `{ "timestamp": -1 }`

---

### 2.6 `alerts`
Outbound HMAC-SHA256 signed notifications dispatched to external fraud desks.
```json
{
  "_id": "ObjectId('66cdc500f1a23b4567890128')",
  "alert_id": "ALT-449102",
  "session_id": "SES-98A4F102CD",
  "event_type": "VOICE_CLONE_IMPERSONATION_DETECTED",
  "risk_level": "critical",
  "risk_score": 88.5,
  "summary": "High-confidence voice clone detected during live call.",
  "payload": {
    "session_id": "SES-98A4F102CD",
    "risk_score": 88.5,
    "risk_level": "critical",
    "timestamp": "2026-08-27T00:15:22.050Z"
  },
  "signature": "c9284e3189ab0f329910eaf81249b671182390af3102a991823948bf819230ab",
  "hmac_key_id": "bank-alert-key-prod-1",
  "delivery_status": "delivered",
  "delivered_at": "2026-08-27T00:15:22.100Z"
}
```
*   **Indexes:** `{ "alert_id": 1 }` (Unique), `{ "session_id": 1 }`, `{ "delivered_at": -1 }`

---

### 2.7 `audit_events`
Immutable SHA-256 hash-chained ledger entries preserving forensic integrity.
```json
{
  "_id": "ObjectId('66cdc600f1a23b4567890129')",
  "entry_id": "EV-992182AB",
  "session_id": "SES-98A4F102CD",
  "entry_type": "INTERVENTION_TRIGGERED",
  "timestamp": "2026-08-27T00:15:22.110Z",
  "actor": "PARAKH_POLICY_ENGINE",
  "payload": {
    "action": "step_up_verify",
    "risk_score": 88.5,
    "deepfake_score": 0.94
  },
  "prev_hash": "9f83c6b25a... (64-character hex string)",
  "hash": "3a1107f91c... (64-character SHA-256 hash of canonical payload + prev_hash)"
}
```
*   **Indexes:** `{ "entry_id": 1 }` (Unique), `{ "session_id": 1 }`, `{ "hash": 1 }`

---

### 2.8 `policies`
Configurable risk thresholds, signal weights, and intervention hold parameters.
```json
{
  "_id": "ObjectId('66cdc700f1a23b4567890130')",
  "policy_name": "strict_banking",
  "is_default": true,
  "weights": {
    "deepfake_detection": 0.35,
    "speaker_verification": 0.30,
    "conversational_urgency": 0.20,
    "prosody_anomalies": 0.15
  },
  "thresholds": {
    "monitor": 30.0,
    "warn": 55.0,
    "step_up_verify": 75.0,
    "terminate_hard_block": 90.0
  },
  "speaker_verification_threshold": 0.65,
  "voice_cloning_sensitivity": 0.95,
  "updated_at": "2026-08-27T00:00:00.000Z"
}
```
*   **Indexes:** `{ "policy_name": 1 }` (Unique)
