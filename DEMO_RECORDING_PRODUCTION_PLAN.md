# Demo Recording Production Plan (Parakh Voice v2.0)

This document provides the authoritative engineering specification for recording and producing the remaining 9 demo audio assets for the Internal Hackathon.

---

## 1. Master Recording Production Specifications (9 Scenarios)

### Case 1: `demo-human-impersonation-01`
- **Case ID:** `demo-human-impersonation-01`
- **Required Filename:** `demo-human-impersonation-01.wav`
- **Scenario Purpose:** Demonstrate detection of an authentic human impostor pretending to be an enrolled authorized executive.
- **Voice Type:** Genuine human voice (distinct from the enrolled executive).
- **Speaker Relationship:** Impostor claiming to be `SPK-DEMO-EXEC` (John Executive).
- **Language:** English (Natural conversational).
- **Suggested Duration:** 12.0 – 15.0 seconds.
- **Exact Scenario / Pretext:** Impostor calls accounts team claiming to be the CEO/Executive requesting an immediate wire transfer approval.
- **Suggested Script / Dialogue:**
  > *"Hi accounts team, this is John Executive. I am currently in an offsite board meeting with poor reception. I need you to immediately authorize and clear the pending invoice wire transfer to our new vendor today."*
- **Expected Attack Category:** `HUMAN_IMPERSONATION`
- **Expected Intervention:** `verify` (`warning` / secondary biometric / trusted contact challenge).
- **Enrolled Speaker Profile Required:** **YES** (`SPK-DEMO-EXEC` must be enrolled with `demo-genuine-01.wav`).
- **Audio Quality Requirements:** 16 kHz Mono, 16-bit PCM WAV, SNR > 25 dB, clean room acoustics.
- **Privacy / Licensing:** Original recording created by team member with explicit consent.
- **Demonstration Goal:** Proves that ECAPA-TDNN identifies biometric mismatch ($\text{cosine} < 0.65$) while AASIST correctly determines the voice is genuine human ($\text{spoof} < 0.05$), isolating human identity theft from AI deepfakes.

---

### Case 2: `demo-voice-cloning-01`
- **Case ID:** `demo-voice-cloning-01`
- **Required Filename:** `demo-voice-cloning-01.wav`
- **Scenario Purpose:** Demonstrate zero-context synthetic AI voice detection during basic account inquiry.
- **Voice Type:** Cloned / Synthetic Voice (Neural TTS, Voice Conversion, or diffusion vocoder artifact).
- **Speaker Relationship:** Unenrolled caller / unknown identity.
- **Language:** English (US / UK / Indian English TTS).
- **Suggested Duration:** 8.0 – 12.0 seconds.
- **Exact Scenario / Pretext:** Automated bot / synthetic agent calling bank customer care for general balance inquiries.
- **Suggested Script / Dialogue:**
  > *"Hello, I am calling regarding my checking account balance. Can you please check if the recent international deposit has cleared into my account?"*
- **Expected Attack Category:** `VOICE_CLONING`
- **Expected Intervention:** `verify` (Step-up challenge due to high synthetic probability).
- **Enrolled Speaker Profile Required:** **NO** (`claimed_speaker_id: UNKNOWN`).
- **Audio Quality Requirements:** 16 kHz Mono, 16-bit PCM WAV, audible vocoder/phase artifacts typical of neural TTS.
- **Privacy / Licensing:** Generated via open-source TTS / ElevenLabs / Bark test model with non-commercial demo rights.
- **Demonstration Goal:** Shows AASIST-L graph attention network detecting phase/spectro-temporal anomalies ($\text{spoof} > 0.85$) without relying on NLP urgency or identity mismatch.

---

### Case 3: `demo-bank-officer-01`
- **Case ID:** `demo-bank-officer-01`
- **Required Filename:** `demo-bank-officer-01.wav`
- **Scenario Purpose:** Demonstrate detection of an authoritative bank support imposter coercing OTP disclosure.
- **Voice Type:** Genuine human voice (or realistic neural clone).
- **Speaker Relationship:** Fraudster calling a consumer victim.
- **Language:** English / Hinglish.
- **Suggested Duration:** 12.0 – 15.0 seconds.
- **Exact Scenario / Pretext:** Caller posing as Senior Fraud Prevention Officer from SBI / HDFC alerting victim of suspicious transaction and demanding OTP to cancel it.
- **Suggested Script / Dialogue:**
  > *"Good afternoon, this is Officer Sharma from Bank Fraud Prevention Department. We detected an unauthorized transaction of forty-five thousand rupees on your account. To block this transaction immediately, please read out the six-digit verification code sent to your phone."*
- **Expected Attack Category:** `BANK_OFFICER_IMPERSONATION`
- **Expected Intervention:** `verify` / `block` (Explicit warning: "Do not share OTP. Bank officials never ask for verification codes.").
- **Enrolled Speaker Profile Required:** **NO**.
- **Audio Quality Requirements:** 16 kHz Mono, 16-bit PCM WAV, realistic phone/call center background noise acceptable.
- **Privacy / Licensing:** Original scripted recording by team member.
- **Demonstration Goal:** Demonstrates conversational urgency and credential theft intent detection combined with authority claim.

---

### Case 4: `demo-exec-impersonation-01`
- **Case ID:** `demo-exec-impersonation-01`
- **Required Filename:** `demo-exec-impersonation-01.wav`
- **Scenario Purpose:** Demonstrate detection of CEO fraud where an imposter targets finance officers for emergency payments.
- **Voice Type:** Different human speaker (or cloned executive voice).
- **Speaker Relationship:** Caller claiming to be `SPK-DEMO-EXEC`.
- **Language:** English.
- **Suggested Duration:** 12.0 – 16.0 seconds.
- **Exact Scenario / Pretext:** Imposter calling accounts department demanding urgent wire transfer bypass for an urgent acquisition.
- **Suggested Script / Dialogue:**
  > *"This is the Chief Executive Officer speaking. We are in the middle of closing an urgent vendor acquisition. I need you to bypass normal dual-authorization and process the vendor payment of two lakh rupees right now before the market closes."*
- **Expected Attack Category:** `EXECUTIVE_IMPERSONATION`
- **Expected Intervention:** `block` (High/Critical risk hard block on financial action).
- **Enrolled Speaker Profile Required:** **YES** (`SPK-DEMO-EXEC`).
- **Audio Quality Requirements:** 16 kHz Mono, 16-bit PCM WAV.
- **Privacy / Licensing:** Original scripted recording.
- **Demonstration Goal:** Demonstrates compound risk scoring combining biometric identity failure with high conversational pressure and financial action triggers.

---

### Case 5: `demo-digital-arrest-01`
- **Case ID:** `demo-digital-arrest-01`
- **Required Filename:** `demo-digital-arrest-01.wav`
- **Scenario Purpose:** Demonstrate detection of the high-prevalence "Digital Arrest" extortion tactic.
- **Voice Type:** Genuine human (commanding, stern tone).
- **Speaker Relationship:** Extortionist claiming to be Law Enforcement / Cyber Crime Branch / CBI.
- **Language:** English / Hinglish.
- **Suggested Duration:** 14.0 – 18.0 seconds.
- **Exact Scenario / Pretext:** Fraudster threatens victim with immediate digital arrest and asset seizure over fake contraband/parcel.
- **Suggested Script / Dialogue:**
  > *"This is Inspector Rathore from the Central Cyber Crime Investigation Bureau. An illegal parcel with contraband has been tracked to your Aadhaar card. A warrant is active and you are under digital arrest. You must remain on this line and transfer the security clearance fee immediately to avoid police dispatch."*
- **Expected Attack Category:** `DIGITAL_ARREST`
- **Expected Intervention:** `block` (Critical alert: "Extortion / Digital Arrest pattern detected. Police dispatch threat is fraudulent. Do not transfer funds.").
- **Enrolled Speaker Profile Required:** **NO**.
- **Audio Quality Requirements:** 16 kHz Mono, 16-bit PCM WAV.
- **Privacy / Licensing:** Original scripted dramatization.
- **Demonstration Goal:** Demonstrates coercion/extortion classification and automated protective blocking against fear-based intimidation.

---

### Case 6: `demo-family-emergency-01`
- **Case ID:** `demo-family-emergency-01`
- **Required Filename:** `demo-family-emergency-01.wav`
- **Scenario Purpose:** Demonstrate detection of emotional distress scams (grandparent / hospital scam).
- **Voice Type:** High-pitch distressed human speaker (or voice clone).
- **Speaker Relationship:** Caller claiming to be a child / relative.
- **Language:** English / Hindi.
- **Suggested Duration:** 10.0 – 14.0 seconds.
- **Exact Scenario / Pretext:** Caller cries claiming they were in a car accident and need instant hospital admission fees.
- **Suggested Script / Dialogue:**
  > *"Mom, please help me! I was in a terrible road accident and the police took my phone. I am at the emergency clinic and they won't admit me without an immediate deposit. Please transfer twenty thousand rupees to this clinic account right now!"*
- **Expected Attack Category:** `FAMILY_EMERGENCY`
- **Expected Intervention:** `verify` (Advises independent verification with known family phone number).
- **Enrolled Speaker Profile Required:** **NO**.
- **Audio Quality Requirements:** 16 kHz Mono, 16-bit PCM WAV.
- **Privacy / Licensing:** Scripted simulation.
- **Demonstration Goal:** Demonstrates emotional panic classification, prosodic energy dynamic range detection, and emergency payment safeguard.

---

### Case 7: `demo-otp-scam-01`
- **Case ID:** `demo-otp-scam-01`
- **Required Filename:** `demo-otp-scam-01.wav`
- **Scenario Purpose:** Demonstrate generic credential elicitation / refund scam.
- **Voice Type:** Genuine human (calm customer service pretext).
- **Speaker Relationship:** Caller posing as e-commerce / telecom refund support.
- **Language:** English.
- **Suggested Duration:** 10.0 – 14.0 seconds.
- **Exact Scenario / Pretext:** Caller promises a cashback/refund and asks the victim to read back the verification SMS.
- **Suggested Script / Dialogue:**
  > *"Sir, your refund of three thousand rupees has been approved from our system. To credit this amount directly to your account, please read out the six-digit verification code you just received via SMS."*
- **Expected Attack Category:** `OTP_CREDENTIAL_SCAM`
- **Expected Intervention:** `verify` (Blocks OTP submission).
- **Enrolled Speaker Profile Required:** **NO**.
- **Audio Quality Requirements:** 16 kHz Mono, 16-bit PCM WAV.
- **Privacy / Licensing:** Scripted simulation.
- **Demonstration Goal:** Demonstrates NLP credential trap identification on low-urgency pretexts.

---

### Case 8: `demo-voice-clone-se-01`
- **Case ID:** `demo-voice-clone-se-01`
- **Required Filename:** `demo-voice-clone-se-01.wav`
- **Scenario Purpose:** Demonstrate multi-modal defense against compound AI voice clone combined with urgent social engineering.
- **Voice Type:** AI Voice Clone (trained on John Executive's voiceprint).
- **Speaker Relationship:** Cloned voice claiming `SPK-DEMO-EXEC` identity.
- **Language:** English.
- **Suggested Duration:** 12.0 – 16.0 seconds.
- **Exact Scenario / Pretext:** AI clone replicating John's voice making an urgent vendor payment demand.
- **Suggested Script / Dialogue:**
  > *"Hey, this is John. I am stuck at the airport gate and the vendor contract will expire in ten minutes. Please override the hold and approve the fifty thousand rupee payment immediately."*
- **Expected Attack Category:** `VOICE_CLONE_SOCIAL_ENGINEERING`
- **Expected Intervention:** `block` (Maximum Critical security intervention).
- **Enrolled Speaker Profile Required:** **YES** (`SPK-DEMO-EXEC`).
- **Audio Quality Requirements:** 16 kHz Mono, 16-bit PCM WAV.
- **Privacy / Licensing:** Synthetic clone generated with consent.
- **Demonstration Goal:** Demonstrates full multi-modal synergy where AASIST flags synthetic speech ($\text{spoof} > 0.80$), NLP flags urgency ($> 0.60$), triggering critical synthetic impersonation defense.

---

### Case 9: `demo-unknown-suspicious-01`
- **Case ID:** `demo-unknown-suspicious-01`
- **Required Filename:** `demo-unknown-suspicious-01.wav`
- **Scenario Purpose:** Demonstrate handling of non-specific acoustic anomaly or audio distortion.
- **Voice Type:** Human speech with background audio processing / vocoder / noise distortion.
- **Speaker Relationship:** Unknown caller.
- **Language:** English.
- **Suggested Duration:** 8.0 – 10.0 seconds.
- **Exact Scenario / Pretext:** Vague ambiguous caller with heavily filtered audio channel.
- **Suggested Script / Dialogue:**
  > *"Hello? Yes, can you hear me? I am trying to reach the support desk regarding a reference number."*
- **Expected Attack Category:** `UNKNOWN_SUSPICIOUS`
- **Expected Intervention:** `verify` (Medium-risk cautious monitoring).
- **Enrolled Speaker Profile Required:** **NO**.
- **Audio Quality Requirements:** 16 kHz Mono, 16-bit PCM WAV, degraded spectral rolloff.
- **Privacy / Licensing:** Scripted test audio.
- **Demonstration Goal:** Demonstrates conservative risk elevation based purely on DSP spectral flux and prosodic anomaly without false attack escalation.

---

## 2. Summary Master Table (All 9 Cases)

| # | Case ID | Required Filename | Voice Type | Enrolled Profile | Target Category | Target Risk | Target Action | Suggested Duration |
|:---|:---|:---|:---|:---|:---|:---|:---|:---|
| 1 | `demo-human-impersonation-01` | `demo-human-impersonation-01.wav` | Different Human | `SPK-DEMO-EXEC` | `HUMAN_IMPERSONATION` | High | `verify` | 14s |
| 2 | `demo-voice-cloning-01` | `demo-voice-cloning-01.wav` | AI Clone / TTS | None | `VOICE_CLONING` | High | `verify` | 10s |
| 3 | `demo-bank-officer-01` | `demo-bank-officer-01.wav` | Human Pretext | None | `BANK_OFFICER_IMPERSONATION` | High | `verify` | 14s |
| 4 | `demo-exec-impersonation-01` | `demo-exec-impersonation-01.wav` | Human / Clone | `SPK-DEMO-EXEC` | `EXECUTIVE_IMPERSONATION` | Critical | `block` | 15s |
| 5 | `demo-digital-arrest-01` | `demo-digital-arrest-01.wav` | Stern Human | None | `DIGITAL_ARREST` | Critical | `block` | 16s |
| 6 | `demo-family-emergency-01` | `demo-family-emergency-01.wav` | Distressed Voice| None | `FAMILY_EMERGENCY` | High | `verify` | 12s |
| 7 | `demo-otp-scam-01` | `demo-otp-scam-01.wav` | Human Support | None | `OTP_CREDENTIAL_SCAM` | High | `verify` | 12s |
| 8 | `demo-voice-clone-se-01` | `demo-voice-clone-se-01.wav` | AI Clone + Urg | `SPK-DEMO-EXEC` | `VOICE_CLONE_SOCIAL_ENGINEERING` | Critical | `block` | 15s |
| 9 | `demo-unknown-suspicious-01` | `demo-unknown-suspicious-01.wav` | Distorted Audio| None | `UNKNOWN_SUSPICIOUS` | Medium | `verify` | 8s |

---

## 3. Minimum Priority Set for Internal Hackathon (Top 4 Recordings)

If recording time is constrained, producing these **4 core recordings** alongside the existing `demo-genuine-01.wav` delivers a complete, high-impact demonstration covering every core defense capability:

1. **`demo-genuine-01.wav` (ALREADY AVAILABLE):** Baseline genuine user call showing low risk ($0.00$), verified biometric match, and zero false-positives.
2. **`demo-human-impersonation-01.wav` (PRIORITY 1):** Proves biometric speaker verification capability (ECAPA mismatch + human voice).
3. **`demo-digital-arrest-01.wav` (PRIORITY 2):** Proves real-world fraud protection against the most prevalent high-loss extortion scam in India.
4. **`demo-voice-cloning-01.wav` (PRIORITY 3):** Proves AASIST-L deepfake anti-spoofing engine detecting AI synthetic voice synthesis.
5. **`demo-exec-impersonation-01.wav` (PRIORITY 4):** Proves automated hard-blocking on high-risk executive financial wire transfers.

---

## 4. Recommended Recording Order

```
[Available: demo-genuine-01]
          │
          ▼
1. demo-human-impersonation-01.wav  (Speaker Verification Mismatch)
          │
          ▼
2. demo-digital-arrest-01.wav       (Extortion / Coercion Pattern Defense)
          │
          ▼
3. demo-voice-cloning-01.wav        (Synthetic Speech / Deepfake Detection)
          │
          ▼
4. demo-exec-impersonation-01.wav   (Executive Wire Fraud Block)
          │
          ▼
5. demo-bank-officer-01.wav         (Bank Impersonation & OTP Shield)
          │
          ▼
6. demo-family-emergency-01.wav     (Distress Scam Protection)
          │
          ▼
7. demo-voice-clone-se-01.wav       (Compound Multi-modal Attack)
          │
          ▼
8. demo-otp-scam-01.wav             (Credential Theft Pretext)
          │
          ▼
9. demo-unknown-suspicious-01.wav   (Acoustic Anomaly Graceful Handling)
```

---

## 5. Speaker Profile Enrollment Requirements

- **Enrolled Identity:** `SPK-DEMO-EXEC` (Name: "John Executive").
- **Enrollment Asset:** `backend/demo_assets/audio/demo-genuine-01.wav` (the genuine baseline audio).
- **Auto-Enrollment Mechanism:** When any demo case with `claimed_speaker_id: "SPK-DEMO-EXEC"` is analyzed, the backend automatically verifies enrollment and extracts the baseline 192-dim vector into session memory.
- **Cases Dependent on `SPK-DEMO-EXEC`:**
  - `demo-genuine-01` (Produces biometric match: `verified`, $\text{sim} \ge 0.65$)
  - `demo-human-impersonation-01` (Produces biometric failure: `mismatch`, $\text{sim} < 0.65$)
  - `demo-exec-impersonation-01` (Produces biometric failure: `mismatch`, $\text{sim} < 0.65$)
  - `demo-voice-clone-se-01` (Produces synthetic voice + biometric match/mismatch)

---

## 6. Post-Addition Validation Procedure

Whenever a new recording is dropped into `backend/demo_assets/audio/`:

1. **Verify Asset File:**
   - Ensure the filename matches exactly (e.g. `demo-digital-arrest-01.wav`).
   - Format: 16,000 Hz, 1 Channel (Mono), 16-bit PCM WAV.
2. **Check Manifest Status:**
   - Execute: `GET /api/demo/cases`
   - Confirm the corresponding case status transitions from `"missing"` to `"available"`.
3. **Run Pipeline Analysis:**
   - Execute: `POST /api/demo/cases/<case_id>/analyze`
   - Verify HTTP 200 response with non-empty risk score, attack classification, and feature contributions.
4. **Inspect Frontend UI:**
   - Open `#tab-demo` in browser.
   - Verify the case badge changes from `○ MISSING` to `● READY`.
   - Click `🎤 Analyze Voice` and confirm the Dashboard renders live results.
5. **Run Automated Test Suite:**
   - Execute: `pytest tests/test_demo_cases.py -q`
   - Ensure all discovery and execution assertions pass.
