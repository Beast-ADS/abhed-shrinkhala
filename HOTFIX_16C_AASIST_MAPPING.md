# HOTFIX 16C: AASIST Class Mapping Corrected

## Root Cause
The validation investigation performed in Hotfix 16B definitively proved that the false-positive anomalies (flagging all genuine speech as VOICE_CLONING and Critical Risk) were caused by a semantic inversion in the interpretation of the AASIST-L output classes.

In `backend/app/voice_intelligence.py`, the `spoof_prob` was mistakenly mapped to the `probs[0]` output from the softmax layer, and `genuine_prob` to `probs[1]`.

## Model Class Contract
The validated model contract for `aasist-l.onnx` is:
- **Class 0 (Index 0):** `BONA_FIDE` / `GENUINE`
- **Class 1 (Index 1):** `SPOOF` / `SYNTHETIC`

When the system fed authentic human speech to the model, it strongly activated Class 0 (e.g. `0.95`). The inversion caused the `RiskEngine` and `AttackClassification` to interpret this as 95% spoofed evidence.

## Corrections Applied
1. **Class Mapping Fixed:**
   - Modified `backend/app/voice_intelligence.py` to correctly map:
     ```python
     genuine_prob = float(probs[0])
     spoof_prob = float(probs[1])
     ```
2. **Model Contract Documentation:**
   - Created `AASIST_MODEL_CONTRACT.md` at the repository root to permanently document the ONNX inference behavior.
3. **Unit Tests Added:**
   - Added `test_aasist_semantics_genuine` and `test_aasist_semantics_spoof` in `tests/test_voice_intelligence_semantics.py` to assert correct interpretation of strongly dominant classes from the ONNX layer.
   - Updated the previously flawed `test_inference_mocked` test in `tests/test_voice_intelligence.py` which had hard-coded the incorrect class expectation.

## Exact Files Changed
- `backend/app/voice_intelligence.py`
- `backend/tests/test_voice_intelligence.py`
- `backend/tests/test_voice_intelligence_semantics.py` (NEW)
- `AASIST_MODEL_CONTRACT.md` (NEW)

## Validation Results

### Upload (Before/After)
- **Before (16B baseline):** `spoof_score = 0.957`, `genuine_score = 0.043`, `Risk Level = HIGH/CRITICAL`
- **After (16C fix):** `spoof_score = 0.000097`, `genuine_score = 0.9999`, `Risk Level = LOW` (`Risk Score = 0.01`)

### Microphone Stream (Before/After)
- **Before (16B baseline):** Rapid acceleration of Risk to >70, driven by the EMA accumulation of ~0.95 spoof probabilities from consecutive windows.
- **After (16C fix):**
  - All spoof probabilities per window remain extremely low (typically `< 0.05`).
  - Raw Risk ranges between `0.0` and `13.0`.
  - Risk Level steadily remains `LOW`.
  - No `VOICE_CLONING` attack classifications are triggered by normal genuine speech.

### Downstream Effects & Existing Security
- Verified that `spoof_score` and `genuine_prob` usages do not suffer from any secondary inversion elsewhere in the repository (`evaluate.py`, `schemas.py`, `attack_classification.py`).
- Existing behavior (Privacy, session isolation, speaker match logic, EMA warming drag) is fully preserved. Determinism remains 100%.

## Remaining Known Issues
- An early-window acoustic/prosody spike occasionally occurs immediately upon speech start (e.g., Risk `38.28` [Medium]). This is a known prosody threshold tuning topic and does not invalidate the AASIST fix.
- Silence/dropout logic behaves correctly as implemented in 16B.
