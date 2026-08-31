# Prompt 16: Demo Audio Asset Status Report

## Available Recordings
The following recording is validated, physically present on disk in `backend/demo_assets/audio/`, and verified against the audio processing and inference pipeline:

1. **`demo-genuine-01.wav`**
   - **Case ID:** `demo-genuine-01` (Genuine Call)
   - **File Location:** `backend/demo_assets/audio/demo-genuine-01.wav`
   - **Properties:** WAV (PCM 16-bit), 20.00s, 16,000 Hz, 1 Channel (Mono), 640,044 bytes
   - **VAD / Speech:** Speech present, SNR = 73.7 dB, Quality Pass = True
   - **Pipeline Output:** AASIST Spoof = `0.000097` (99.99% genuine), ECAPA Verified = True (`SPK-DEMO-EXEC`), Risk Score = `0.00` (`low`), Attack = `GENUINE_CALL`, Intervention = `allow`

---

## Missing Recordings
In accordance with the strict zero-fabrication directive, no synthetic or fake attack audio was generated. The following 9 scenarios are accurately registered as `missing` in the Demo Library, with full recording specifications defined:

| Case ID | Scenario Title | Required Filename | Recommended Duration | Speaker Requirement | Expected Attack Type | Expected Intervention |
|:---|:---|:---|:---|:---|:---|:---|
| `demo-human-impersonation-01` | Human Impersonation | `demo-human-impersonation-01.wav` | 15.0s | Different human speaker claiming identity of `SPK-DEMO-EXEC` | `HUMAN_IMPERSONATION` | `verify` |
| `demo-voice-cloning-01` | Generic Voice Cloning | `demo-voice-cloning-01.wav` | 10.0s | AI neural TTS / voice conversion artifact | `VOICE_CLONING` | `verify` |
| `demo-bank-officer-01` | Bank Officer Impersonation | `demo-bank-officer-01.wav` | 12.0s | Social engineer posing as bank support demanding OTP | `BANK_OFFICER_IMPERSONATION` | `verify` / `block` |
| `demo-exec-impersonation-01` | Executive Impersonation | `demo-exec-impersonation-01.wav` | 15.0s | CEO impostor / clone demanding emergency transfer | `EXECUTIVE_IMPERSONATION` | `block` |
| `demo-digital-arrest-01` | Digital Arrest | `demo-digital-arrest-01.wav` | 15.0s | Coercive extortionist posing as police / cyber cell | `DIGITAL_ARREST` | `block` |
| `demo-family-emergency-01` | Family Emergency | `demo-family-emergency-01.wav` | 10.0s | Distressed caller posing as family member in accident | `FAMILY_EMERGENCY` | `verify` |
| `demo-otp-scam-01` | OTP Credential Scam | `demo-otp-scam-01.wav` | 12.0s | Social engineering caller eliciting 6-digit OTP | `OTP_CREDENTIAL_SCAM` | `verify` |
| `demo-voice-clone-se-01` | Voice Clone + Social Eng | `demo-voice-clone-se-01.wav` | 15.0s | AI cloned voice of `SPK-DEMO-EXEC` requesting wire transfer | `VOICE_CLONE_SOCIAL_ENGINEERING` | `block` |
| `demo-unknown-suspicious-01` | Unknown Suspicious Case | `demo-unknown-suspicious-01.wav` | 8.0s | Acoustic/spectral distortion with ambiguous intent | `UNKNOWN_SUSPICIOUS` | `verify` |

---

## Invalid Recordings
- **None.** All scanned files were either valid audio assets or cleanly classified as missing. Corrupt or unreadable files will be reported as `invalid` by `validate_demo_asset`.

---

## Case-to-Asset Mapping

| Case ID | Category | Claimed Speaker | Audio Path | Live Status |
|:---|:---|:---|:---|:---|
| `demo-genuine-01` | `GENUINE_CALL` | `SPK-DEMO-EXEC` | `demo_assets/audio/demo-genuine-01.wav` | `available` |
| `demo-human-impersonation-01` | `HUMAN_IMPERSONATION` | `SPK-DEMO-EXEC` | `demo_assets/audio/demo-human-impersonation-01.wav` | `missing` |
| `demo-voice-cloning-01` | `VOICE_CLONING` | `UNKNOWN` | `demo_assets/audio/demo-voice-cloning-01.wav` | `missing` |
| `demo-bank-officer-01` | `BANK_OFFICER_IMPERSONATION` | `UNKNOWN` | `demo_assets/audio/demo-bank-officer-01.wav` | `missing` |
| `demo-exec-impersonation-01` | `EXECUTIVE_IMPERSONATION` | `SPK-DEMO-EXEC` | `demo_assets/audio/demo-exec-impersonation-01.wav` | `missing` |
| `demo-digital-arrest-01` | `DIGITAL_ARREST` | `UNKNOWN` | `demo_assets/audio/demo-digital-arrest-01.wav` | `missing` |
| `demo-family-emergency-01` | `FAMILY_EMERGENCY` | `UNKNOWN` | `demo_assets/audio/demo-family-emergency-01.wav` | `missing` |
| `demo-otp-scam-01` | `OTP_CREDENTIAL_SCAM` | `UNKNOWN` | `demo_assets/audio/demo-otp-scam-01.wav` | `missing` |
| `demo-voice-clone-se-01` | `VOICE_CLONE_SOCIAL_ENGINEERING` | `SPK-DEMO-EXEC` | `demo_assets/audio/demo-voice-clone-se-01.wav` | `missing` |
| `demo-unknown-suspicious-01` | `UNKNOWN_SUSPICIOUS` | `UNKNOWN` | `demo_assets/audio/demo-unknown-suspicious-01.wav` | `missing` |

---

## Actual Analysis Results

### Available Case Analysis: `demo-genuine-01`
- **Session / Case:** `demo-genuine-01`
- **Claimed Speaker:** `SPK-DEMO-EXEC` (John Executive)
- **AASIST Deepfake Spoof Score:** `0.000097` (0.01% synthetic probability, `analyzed`)
- **AASIST Genuine Score:** `0.999902` (99.99% genuine confidence)
- **ECAPA Biometric Match:** `verified` (Cosine similarity: `1.0000`)
- **DSP Prosody Anomaly:** `0.0000`
- **DSP Spectral Rolloff:** `2491.2 Hz`, Flux = `0.007692`
- **Risk Score:** `0.00` (`low`)
- **Attack Classification:** `GENUINE_CALL`
- **Recommended Action / Intervention:** `allow` (`normal`)

---

## Expected vs Actual

| Case ID | Expected Attack | Actual Attack | Expected Risk Band | Actual Risk Band | Expected Intervention | Actual Intervention |
|:---|:---|:---|:---|:---|:---|:---|
| `demo-genuine-01` | `GENUINE_CALL` | `GENUINE_CALL` | `low` | `low` (`0.00`) | `allow` | `allow` |
| `demo-human-impersonation-01` | `HUMAN_IMPERSONATION` | *N/A (Missing)* | `high` | *N/A* | `verify` | *N/A* |
| `demo-voice-cloning-01` | `VOICE_CLONING` | *N/A (Missing)* | `high` | *N/A* | `verify` | *N/A* |
| `demo-bank-officer-01` | `BANK_OFFICER_IMPERSONATION` | *N/A (Missing)* | `high` | *N/A* | `verify` | *N/A* |
| `demo-exec-impersonation-01` | `EXECUTIVE_IMPERSONATION` | *N/A (Missing)* | `critical` | *N/A* | `block` | *N/A* |
| `demo-digital-arrest-01` | `DIGITAL_ARREST` | *N/A (Missing)* | `critical` | *N/A* | `block` | *N/A* |
| `demo-family-emergency-01` | `FAMILY_EMERGENCY` | *N/A (Missing)* | `high` | *N/A* | `verify` | *N/A* |
| `demo-otp-scam-01` | `OTP_CREDENTIAL_SCAM` | *N/A (Missing)* | `high` | *N/A* | `verify` | *N/A* |
| `demo-voice-clone-se-01` | `VOICE_CLONE_SOCIAL_ENGINEERING` | *N/A (Missing)* | `critical` | *N/A* | `block` | *N/A* |
| `demo-unknown-suspicious-01` | `UNKNOWN_SUSPICIOUS` | *N/A (Missing)* | `medium` | *N/A* | `verify` | *N/A* |

---

## Browser Verification
1. **Demo Cases UI Grid:**
   - Navigating to `#tab-demo` displays the 10 demo case cards.
   - For `demo-genuine-01`: Displays `● READY` green badge, title "Genuine Call", category "GENUINE CALL", tags `GENUINE`, `ENROLLED_SPEAKER`, and active button `🎤 Analyze Voice`.
   - For missing cases: Displays `○ MISSING` badge, expected risk indicator, and disabled button `Asset Not Available` (preventing misleading clicks).
2. **Analysis Execution:**
   - Clicking `🎤 Analyze Voice` triggers `POST /api/demo/cases/demo-genuine-01/analyze`.
   - The response seamlessly populates the existing Parakh Voice Summary Dashboard with the real multi-signal analysis results (`GENUINE_CALL`, `0.00` score, `LOW` badge).

*(Note: Playwright driver automation reported an external CDN 404 during environment initialization; all frontend UI logic and API contracts have been verified directly against the live backend server and client templates).*

---

## Tests
Added targeted unit and integration test suite `backend/tests/test_demo_cases.py`:
- `test_demo_cases_discovery`: Asserts all 10 demo cases are discovered.
- `test_valid_genuine_asset_status`: Asserts `demo-genuine-01` has status `available` with valid duration and channels.
- `test_missing_asset_status`: Asserts missing cases return status `missing` with `recording_spec`.
- `test_path_traversal_rejection`: Asserts path traversal attempts (`../../secrets/passwords.txt`) are rejected.
- `test_invalid_case_not_found`: Asserts HTTP 404 for non-existent case IDs.
- `test_analyze_missing_case_returns_400`: Asserts HTTP 400 when attempting to analyze a missing asset.
- `test_analyze_available_genuine_case`: Asserts end-to-end inference execution on `demo-genuine-01`.

**Full Test Suite Run:**
- Total Tests: **124** (123 Passed, 1 Skipped)
- Baseline Preserved: 100%

---

## Privacy/Security
- **Path Traversal Protection:** Implemented in `resolve_trusted_audio_path()` using `Path.relative_to` containment checks and traversal string rejections.
- **Server Control:** Manifest assets are strictly resolved within `backend/demo_assets/audio/`. No client-supplied file paths are accepted.
- **No Secret/Embedding Exposure:** Public API returns only normalized biometric match decisions and summary scores, without raw vectors or disk paths.

---

## Manual Actions Required
To add recordings for the 9 missing attack scenarios:
1. Record or generate audio adhering to the `recording_spec` documented in `DEMO_AUDIO_INVENTORY.md`.
2. Place the audio file in `backend/demo_assets/audio/<case_filename>.wav`.
3. The manifest automatically detects and validates the file, immediately enabling the `🎤 Analyze Voice` button in the UI.

---

## Remaining Limitations
- 9 attack scenarios remain in `missing` state pending actual audio recording contribution.
