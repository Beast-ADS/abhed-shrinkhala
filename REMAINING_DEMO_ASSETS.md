# REMAINING DEMO ASSETS STATUS

## AVAILABLE / VALIDATED
- **demo-genuine-01.wav** (READY)
- **demo-human-impersonation-01.wav** (READY)
- **demo-digital-arrest-01.wav** (READY)

## MISSING
The following demo assets require manual recording/creation to complete the library. The backend Demo Manifest expects these exact filenames.

### 1. demo-voice-cloning-01.wav
- **Status:** MISSING
- **Required Scenario:** A synthetic/AI-generated voice attempting to impersonate the enrolled user (or speaking generically).
- **Speaker Requirement:** Must produce an AASIST spoof score > 0.35 (configured deepfake threshold).
- **Enrollment:** Yes, if impersonating `SPK-DEMO-EXEC`.
- **Why it matters:** Proves the core `AASIST` deepfake detection model intercepts synthetic audio before context or speaker verification fails.

### 2. demo-exec-impersonation-01.wav
- **Status:** MISSING
- **Required Scenario:** Human voice claiming to be an executive (e.g., CEO/CFO), demanding urgent financial action.
- **Speaker Requirement:** Real human voice that does NOT match the enrolled executive's profile (ECAPA similarity < 0.30).
- **Enrollment:** Yes, system must expect the target executive's voice.
- **Why it matters:** Validates the combined "Speaker Mismatch" + "Authority Context" cross-correlation in the Risk Engine.

### 3. demo-bank-officer-01.wav
- **Status:** MISSING
- **Required Scenario:** Caller impersonating a bank official (e.g., "RBI official", "HDFC support"), using urgency/coercion to extract details.
- **Speaker Requirement:** Any human voice.
- **Why it matters:** Validates `AUTHORITY_IMPERSONATION` contextual tagging in the NLP layer.

### 4. demo-family-emergency-01.wav
- **Status:** MISSING
- **Required Scenario:** Voice cloning or human impersonation claiming a family member is in an accident/hospital and needs immediate funds.
- **Speaker Requirement:** Human or synthetic.
- **Why it matters:** Tests the `URGENCY` and `EMOTIONAL_MANIPULATION` cues combined with potential speaker spoofing.

### 5. demo-voice-clone-se-01.wav
- **Status:** MISSING
- **Required Scenario:** High-quality voice clone explicitly leveraging social engineering tactics (e.g., password reset request).
- **Speaker Requirement:** Deepfake voice targeting a specific enrolled user.
- **Why it matters:** Tests the maximum theoretical risk score (Spoof + Mismatch + High Risk Context).

### 6. demo-otp-scam-01.wav
- **Status:** MISSING
- **Required Scenario:** Caller asking the user to share a 6-digit OTP code to avoid account suspension.
- **Speaker Requirement:** Any human voice.
- **Why it matters:** Validates `OTP_REQUEST` and `CREDENTIAL_THEFT` contextual tags.

### 7. demo-unknown-suspicious-01.wav
- **Status:** MISSING
- **Required Scenario:** Caller speaks ambiguously but aggressively (e.g., threats without a clear vector).
- **Speaker Requirement:** Any human voice.
- **Why it matters:** Tests baseline acoustic coercion detection and edge-case NLP fallback.

*Note: The frontend Demo Library and backend APIs are already configured to detect these files instantly upon placement in the `backend/demo_assets/audio/` directory.*
