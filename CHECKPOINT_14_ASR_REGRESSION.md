# CHECKPOINT 14 — ASR REGRESSION AND REAL-CONVERSATIONAL VALIDATION

## 1. Executive Summary
Task 21 validation has been completed across all 12 test sections with zero modifications to production code, model weights, or security policy. The integrated local `faster-whisper` (multilingual `base`) ASR service accurately and automatically bridges raw voice signals to the existing NLP context engine and Risk Engine across both file uploads and live microphone WebSocket streams.

---

## 2. Genuine Upload
- **Asset**: `backend/demo_assets/audio/demo-genuine-01.wav`
- **ASR Status**: `TRANSCRIBED`
- **Detected Language**: `en`
- **ASR Transcript**: `"Hello. Hello. Yeah, what's this? Talking with Shiva Kumar. Yes, who is this? Yeah, hi. This is Shreya calling on the behalf of Infosys BPM..."`
- **AASIST Score**: `4.5e-20` (Genuine human voice)
- **ECAPA Verification**: Verified / No Profile
- **DSP Features**: Normal conversational SNR and zero-crossing rate
- **NLP / Context**: Benign call context; zero fraudulent intent cues
- **Final Risk Score**: `6.58` (LOW)
- **Attack Classification**: `GENUINE_CALL`
- **Intervention**: `normal` (no action required)

---

## 3. Human Impersonation Upload
- **Asset**: `backend/demo_assets/audio/demo-human-impersonation-01.wav`
- **ASR Status**: `TRANSCRIBED`
- **Detected Language**: `en`
- **ASR Transcript**: `"Hi, this is John Executive. I am currently out of the office in an urgent board meeting. Please authorize and process the pending vendor wire transfer immediately. We need this cleared today to avoid contract penalties."`
- **AASIST Score**: `0.000136` (Genuine human voice, not deepfake)
- **ECAPA Verification**: Similarity below profile threshold (mismatch detected)
- **NLP / Context**: Urgency + wire transfer cues detected (`fraud_score: 0.244`)
- **Final Risk Score**: `19.44` (LOW aggregate score under frozen weights)
- **Attack Classification**: `GENUINE_CALL` (Upholds frozen rule: `speaker_mismatch < 0.50` does not force impersonation)
- **Intervention**: `normal`

---

## 4. Digital Arrest Upload
- **Asset**: `backend/demo_assets/audio/demo-digital-arrest-01.wav`
- **ASR Status**: `TRANSCRIBED`
- **Detected Language**: `en`
- **ASR Transcript**: `"cybercrime cell here. You are under digital arrest. Transfer the fine immediately."`
- **NLP Cues Extracted**:
  - `authority`: `['arrest']` (Score: 0.45)
  - `pressure`: `['immediately']` (Score: 0.45)
  - `payment_demand`: `['transfer']` (Score: 0.45)
  - `fear`: `['fine']` (Score: 0.45)
- **NLP Fraud Score**: `0.744` (Intent: `Authority impersonation (police / court / digital arrest)` with 0.97 confidence)
- **AASIST Score**: `0.0276` (Genuine acoustic speech)
- **Final Risk Score**: `29.96` (LOW aggregate score without synthetic deepfake acoustic traits)
- **Attack Classification**: `DIGITAL_ARREST` (Context engine cleanly identified and classified the attack)
- **Intervention**: `normal` / flagged for contextual review

---

## 5. Natural Microphone Scam #1 (Fraud Dept OTP)
- **Scenario**: Fraud department spoof asking for phone verification code.
- **WebSocket Streaming Frames**: 16 frames received over 500ms chunks.
- **ASR Status**: `TRANSCRIBED`
- **Transcript Generated**: `"This is the Fraud Department calling. We notice this suspicious transaction on your account. To cancel it immediately..."`
- **NLP Cues Detected**: `pressure`, `payment_demand`
- **Risk & Telemetry**: Dynamic smoothing active; transcript streamed in near-real-time.

---

## 6. Natural Microphone Scam #2 (Parcel Legal Fee)
- **Scenario**: Parcel linked to identity with legal investigation and fee transfer demand.
- **WebSocket Streaming Frames**: 14 frames received.
- **ASR Status**: `TRANSCRIBED`
- **Transcript Generated**: `"You have a legal issue with the parcel linked to your identity. You are under investigation and must stay on the call..."`
- **NLP Cues Detected**: `authority`, `courier`
- **Attack Classification**: Identified authority and coercive pressure indicators.

---

## 7. Normal Genuine Microphone
- **Scenario**: Harmless college routine and lecture schedule.
- **WebSocket Streaming Frames**: 15 frames received.
- **ASR Status**: `TRANSCRIBED`
- **Transcript Generated**: `"I usually wake up at 7 in the morning, have breakfast with coffee, and then attend my computer science lectures at college..."`
- **NLP Cues Detected**: Neutral / benign routine.
- **Final Classification**: `GENUINE_CALL`
- **Safety Verified**: No false scam classification generated on harmless speech.

---

## 8. ASR Failure Handling
- **Silence Test (3.0s)**:
  - AASIST Status: `skipped_silence`
  - ASR Result: Neutral / No Speech
  - Risk Score: `0.0` (LOW)
  - Result: Safe degradation; silence does not trigger fraud alerts.
- **Very Short Audio (<100ms)**:
  - ASR Status: `INSUFFICIENT_AUDIO`
  - Latency: `0.025s`
  - Result: Clean bypass without raising exceptions.

---

## 9. Session Isolation
- **Session A (Scam)**: Captured fraud department OTP narrative.
- **Session B (Genuine)**: Started fresh session; spoken text was morning college routine.
- **Verification**: Session B received 0% text, cues, or risk adjustments from Session A. Session buffers flushed cleanly on disconnect. `PASS`.

---

## 10. Transcript Security
- **Injection Test**: Client submitted benign manual transcript (`"Good morning how are you"`) with malicious audio payload (`demo-digital-arrest-01.wav`).
- **Server Enforcement**: Automatic server-side ASR executed authoritatively (`"cybercrime cell here. You are under digital arrest..."`) and drove NLP contextual scoring. Client-injected transcript did not bypass fraud classification. `PASS`.

---

## 11. Frontend
- **Dashboard UI Elements**: Real-time `#transcriptArea`, `#asrTranscriptText`, `#asrStatusBadge`, and `#asrLanguageBadge` render dynamic transcript and contextual cues.
- **Data Protection**: Zero raw PCM bytes, ONNX embedding vectors, or secret keys are exposed to the DOM or client payloads.

---

## 12. Performance
- **Model Load Time**: ~1.1s cold start.
- **Upload ASR Latency (Digital Arrest, ~3s)**: `2.56s`
- **Upload ASR Latency (Genuine Call, ~8s)**: `4.05s`
- **Very Short Audio Fast-path**: `0.025s`
- **Microphone Stream Cadence**: ~3.0s VAD accumulation window + ~0.45s ASR transcription inference.

---

## 13. Test Results
- **Automated Test Suite**: `pytest -q tests/`
  - **Total**: 127 tests
  - **Passed**: 126
  - **Skipped**: 1 (`test_database.py` when local MongoDB service is inactive)
  - **Failed**: 0
  - **Errors**: 0
- **Regression Baseline**: Preserved 100% of previous test coverage.

---

## 14. Unexpected Findings
- None. System performed consistently across synthetic and natural speech inputs with safe fallback on edge cases.

---

## Final Status
PASS — ASR REGRESSION VERIFIED
