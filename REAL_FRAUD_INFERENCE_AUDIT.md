# Real Fraud Inference Audit

## Test Data
- **Filename:** `backend/demo_assets/audio/demo-digital-arrest-01.wav`
- **Duration:** 7.89 seconds
- **Sample Rate:** 16,000 Hz
- **Source:** Local synthesized attack asset
- **Speech Language:** English
- **Scenario:** Digital Arrest / Authority Impersonation
- **Transcript:** "Cyber crime cell here. You are under digital arrest. Transfer the fine immediately."

## Upload Pipeline Trace
When the real scam recording is uploaded via `/api/call/upload` WITHOUT a manual transcript:
1. **Audio Decoding:** Processed cleanly (7.89s).
2. **AASIST Inference:** Extracting a spoof score of `0.0277` (low spoof probability, genuine human acoustic qualities).
3. **ECAPA:** Status is `no_profile`.
4. **DSP:** Prosody score is `0.0`.
5. **Speech-to-Text:** **NOT EXECUTED.** The endpoint does not perform automatic speech recognition.
6. **NLP / Context Extraction:** Bypassed due to empty text context.
7. **Risk Engine Input:** Context context score is computed as `0.0` or unavailable.
8. **Final Risk:** `1.94` (`LOW`).
9. **Final Classification:** `GENUINE_CALL`.

## Microphone Pipeline Trace
When audio is streamed via WebSocket to `/ws/audio/stream/{session_id}`:
1. Audio arrives in 500ms chunks.
2. AASIST, ECAPA, and DSP operate continuously per window.
3. No transcript is generated or transmitted through the pipeline.
4. The `VoiceImpersonationContext` object is initialized with `text_context=None`.
5. As a result, the conversational context is structurally missing, yielding a `0.0` context contribution.
6. The stream produces `LOW` risk and `GENUINE_CALL` telemetry frames indefinitely.

## AASIST
AASIST is performing correctly. It evaluates the *acoustic artifacting* of the signal, not the conversational intent. For `demo-digital-arrest-01.wav` (a high-quality clean recording), AASIST outputs `0.0277` (Genuine). This is the expected and correct behavior. AASIST cannot determine if the speaker is a criminal, only whether the speech is synthetically generated or re-transmitted.

## ECAPA
ECAPA functions correctly but evaluates *biometric match*, not intent. Since the attacker is not enrolled, ECAPA outputs `no_profile`.

## DSP
DSP extracts VAD and basic temporal/spectral properties, but does not transcribe phonemes to textual meaning.

## Speech-to-Text / ASR
**CRITICAL FINDING:** There is NO automatic speech-to-text (ASR) integrated into the backend audio processing pipeline. 
- The backend relies entirely on the client supplying the `transcript` explicitly (e.g., via Form data for uploads). 
- In the microphone path, no transcript is supplied.
- "Audio automatically becomes transcript" is **FALSE**.
- "Transcript must be supplied separately" is **TRUE**.

## NLP / Context
When a transcript *is* explicitly supplied (Case B), the NLP module successfully extracts cues: `pressure`, `payment_demand`, `authority`, `fear`. It accurately recognizes the `DIGITAL_ARREST` threat. However, without ASR in the pipeline, the NLP module is completely blind during real unannotated audio ingestion.

## Risk Engine
Without `text_context`, the Risk Engine appropriately rescales weights to available signals. Since `deepfake` is 0.03, `speaker` is unavailable, and `prosody` is 0.0, the aggregated risk score is inherently `LOW` (1.94).

When `text_context` is supplied (Case B), the Context contribution jumps to 28.57, drastically elevating the risk and changing the classification logic.

## Attack Classification
The attack classifier uses a combination of biometric mismatch, synthetic voice cues, and NLP context. Without NLP context, it defaults to `GENUINE_CALL` unless there is overwhelming evidence of biometric spoofing.

## Intervention
Interventions (like `block`) are gated behind risk thresholds and categorical threat classifications. Since the risk is kept artificially low by the missing ASR, no intervention is triggered.

## Upload vs Microphone
- **Live Microphone:** Consistently produces LOW risk for scam audio because it has no mechanism to accept or generate a transcript.
- **Upload (No Transcript):** Produces LOW risk for the same reason.
- **Upload (With Transcript):** Produces ACCURATE threat classification (`DIGITAL_ARREST`, `FRAUD`) and recommended `block` interventions.

## Model vs System Diagnosis
**D. CONTEXT/ASR GAP**
This is purely an architectural integration gap. The AI models (AASIST, ECAPA, Risk Engine, NLP Classifier) are functioning correctly. The system simply fails to convert raw audio into the text required by the downstream NLP and Risk modules.

## Root Cause
The `VoiceImpersonationContext` requires textual data to identify fraud intent. Because the backend lacks an ASR (Speech-to-Text) transcription module, raw audio is never converted to text, leaving the Context feature permanently null during real-world ingestion.

## Minimum Required Fix
To fully enable intent-based fraud detection for live or unannotated audio, the pipeline must integrate an ASR component (e.g., Whisper, conformer) immediately after VAD/segmentation.

The required flow is:
`Audio -> VAD -> ASR -> Transcript -> NLP -> Risk Context`

## Current Capability Statement
Does the current project honestly support the claim: "Detects scam/fraud context directly from uploaded/live speech."?
**NO.**
The system currently detects scam/fraud context *only* from manually supplied text transcripts. It cannot derive context directly from raw speech.

## Recommendation
The finding is diagnostic. We recommend reviewing the MVP requirements to determine if integrating an ASR (like `openai-whisper` or a smaller, faster model for real-time streaming) is feasible for the Internal Hackathon milestone, or if the demo should rely on explicitly providing transcripts alongside the audio (e.g., via the frontend `simulator.js` which currently leverages the browser's Web Speech API).
