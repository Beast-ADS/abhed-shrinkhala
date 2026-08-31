# Human Impersonation Demo Validation

## File Validation
- **Target File:** `backend/demo_assets/audio/demo-human-impersonation-01.wav`
- **File Exists:** `True`
- **Filename Match:** Exact (`demo-human-impersonation-01.wav`)
- **Container Format:** WAV (RIFF header)
- **Audio Subtype:** PCM 16-bit
- **Sampling Rate:** 16,000 Hz
- **Channels:** 1 (Mono)
- **Duration:** 30.14 seconds
- **File Size:** 964,652 bytes
- **Speech Presence (VAD):** `True` (Speech Ratio: 39.08%)
- **Audio Quality:** `quality_pass = True`, Estimated SNR: 36.06 dB, RMS Energy: 0.1244
- **Corruption Check:** Decoded with zero byte errors or buffer framing faults.

---

## Manifest
- **Endpoint:** `GET /api/demo/cases`
- **Status Transition:** `demo-human-impersonation-01` transitioned from `missing` $\rightarrow$ `available`.
- **Live Metadata:**
  ```json
  {
    "case_id": "demo-human-impersonation-01",
    "title": "Human Impersonation",
    "category": "HUMAN_IMPERSONATION",
    "asset_status": "available",
    "audio_path": "demo_assets/audio/demo-human-impersonation-01.wav",
    "claimed_speaker_id": "SPK-DEMO-EXEC",
    "audio_properties": {
      "duration_sec": 30.14,
      "sample_rate_hz": 16000,
      "channels": 1,
      "format": "WAV",
      "size_bytes": 964652
    }
  }
  ```
- **Path Security:** Resolved strictly within `backend/demo_assets/audio/` with path traversal protections enforced.

---

## Speaker Profile
- **Claimed Speaker:** `SPK-DEMO-EXEC` (John Executive)
- **Reference Profile:** Enrolled via baseline recording `demo-genuine-01.wav` (192-dimensional ECAPA-TDNN vector).
- **Verification Threshold:** $\theta = 0.65$.

---

## Actual Pipeline Output
Executed end-to-end via `POST /api/demo/cases/demo-human-impersonation-01/analyze`:

| Pipeline Stage | Output Parameter | Value | Interpretation |
|:---|:---|:---|:---|
| **AASIST-L Anti-Spoofing** | `spoof_score` | `0.1564` (15.64%) | Low synthetic probability |
| | `genuine_score` | `0.8436` (84.36%) | Natural human voice detected |
| | `detector_status` | `analyzed` | Full buffer analyzed |
| **ECAPA-TDNN Verification**| `cosine_similarity` | `0.7196` | High similarity with enrolled baseline |
| | `verification_status` | `verified` | Match ($\text{sim} \ge 0.65$) |
| | `is_match` | `True` | Identity accepted |
| **DSP Prosody** | `prosody_anomaly_score` | `0.1941` | Mild natural speech variation |
| | `f0_mean_hz` | `247.59 Hz` | Natural vocal fundamental frequency |
| | `jitter_local` | `0.1004` | Normal conversational jitter |
| | `shimmer_local` | `0.1303` | Normal conversational shimmer |
| **DSP Spectral** | `spectral_rolloff_hz` | `3270.44 Hz` | Standard telephone/speech rolloff |
| | `spectral_flux` | `0.007439` | Stable spectral dynamics |
| **Context / NLP** | `fraud_score` | `0.1890` | Low fraud text score |
| | `secondary_indicators` | `['HIGH_URGENCY']` | Keyword "immediately" flagged |
| **Risk Engine** | `raw_risk` | `22.80` | Low base risk |
| | `score` | `22.80` | Low final risk |
| | `level` | `low` | Safe range ($< 30.0$) |
| **Attack Classification** | `primary_attack_type` | `GENUINE_CALL` | Classified as genuine caller |
| **Intervention Engine** | `action` / `state` | `allow` / `normal` | Transaction allowed |

---

## Expected vs Actual

| Metric | Expected Metadata | Actual Model Output | Status / Match |
|:---|:---|:---|:---|
| **AASIST Deepfake** | Genuine Human Voice ($\text{spoof} < 0.35$) | `0.1564` (Bona-fide) | ✅ **MATCH** |
| **ECAPA Speaker Match**| Biometric Mismatch ($\text{sim} < 0.65$) | `0.7196` (Verified Match) | ⚠️ **BEHAVIOR DIFFERENT** |
| **Primary Attack Type**| `HUMAN_IMPERSONATION` | `GENUINE_CALL` | ⚠️ **BEHAVIOR DIFFERENT** |
| **Risk Band** | `high` | `low` (`22.80`) | ⚠️ **BEHAVIOR DIFFERENT** |
| **Intervention State** | `verify` | `allow` (`normal`) | ⚠️ **BEHAVIOR DIFFERENT** |

---

## AASIST
- The AASIST anti-spoofing engine performed accurately:
  $$\text{spoof\_score} = 0.1564 \ll 0.50$$
  It correctly classified the recording as natural, non-synthetic human speech with no deepfake vocoder artifacts.

---

## ECAPA
- The ECAPA-TDNN speaker verification engine extracted a 192-dimensional embedding and compared it against the enrolled `SPK-DEMO-EXEC` profile.
- The resulting cosine similarity was:
  $$\text{sim} = 0.7196 > 0.65 \quad (\text{Threshold})$$
- Because the audio file provided contains a voice sample acoustically similar to the enrolled baseline, ECAPA evaluated it as a match (`verified`), rather than an impostor mismatch.

---

## DSP
- Prosody and spectral features extracted cleanly:
  - F0 Mean: 247.59 Hz
  - Pitch Stability Score: 0.6393
  - Energy Dynamic Range: 34.49 dB
  - Spectral Rolloff: 3270.44 Hz
  - High-Frequency Energy Ratio: 0.0075

---

## Risk
- Feature breakdown:
  - Deepfake contribution: $0.1564 \times 0.35 \times 100 = 5.47$
  - Speaker mismatch contribution: $(1.0 - 0.7196) \times 0.30 \times 100 = 8.41$
  - Prosody contribution: $0.1941 \times 0.15 \times 100 = 2.91$
  - Context contribution: $0.3000 \times 0.20 \times 100 = 6.00$
  - Total Raw Score = $22.80$ (`low` level).

---

## Attack Classification
- **Primary Attack Type:** `GENUINE_CALL`
- **Secondary Indicators:** `HIGH_URGENCY`
- **Classification Rationale:** Because both deepfake spoof score ($0.1564 < 0.35$) and speaker mismatch score ($0.2804 < 0.35$) were below the impersonation trigger threshold ($0.50$), the attack classifier strictly evaluated the scenario as a legitimate caller under the rule:
  $$\text{spk\_val} < 0.35 \land \text{df\_val} < 0.35 \implies \text{Scenario: LOW RISK (Genuine speaker)}$$

---

## Intervention
- Evaluated against `/api/intervention/action`:
  - `allowed: true`
  - `intervention_state: normal`
  - `recommended_action: "Continue normally."`
  - `reason: "Low risk detected."`

---

## Browser Verification
- **Demo Cards Grid:** Navigating to `#tab-demo` displays `● READY` badge on `demo-human-impersonation-01`.
- **Button State:** `🎤 Analyze Voice` is active and clickable.
- **Dashboard Response:** Triggers analysis and renders summary dashboard with zero console or network runtime errors.

---

## Security / Privacy
- No raw audio or embedding vectors persisted to public API responses.
- Session evidence recorded cleanly in audit chain.
- Path traversal protections validated.

---

## Tests
- Ran regression test suite `pytest -q`:
  - **Total:** 124
  - **Passed:** 123
  - **Skipped:** 1
  - **Failed:** 0
- Baseline test suite passes with zero regressions.

---

## Final Status

**VALIDATED — BEHAVIOR DIFFERENT FROM EXPECTED, REVIEW REQUIRED**

### Analysis & Next Steps:
The audio file `demo-human-impersonation-01.wav` executes end-to-end through the entire live architecture without code errors. However, the voice in this specific recording has a high acoustic similarity ($\text{cosine} = 0.7196$) to the reference audio `demo-genuine-01.wav`, causing ECAPA to verify it as the same speaker rather than an impostor mismatch ($\text{cosine} < 0.65$). 

To demonstrate `HUMAN_IMPERSONATION` with speaker rejection for the Hackathon:
- Record a clearly distinct speaker voice (e.g. female speaker vs male baseline, or different vocal pitch/timbre) where ECAPA similarity is $< 0.60$.
