# CHECKPOINT 2 INDEPENDENT QA & INTEGRATION REPORT
**Project:** Parakh Voice v2.0 (SIH 2026 Real-Time Voice Cloning Detection)  
**Evaluation Target:** Audio Ingestion, Common Audio Preprocessing, Gateway Streaming, & Legacy Regression  
**Date:** 2026-08-27  

---

## 1. Executive Summary

An exhaustive independent integration and QA audit was performed across the backend test suite, application runtime, browser frontend, WebSocket transport, audio decoding pipeline, DSP feature extractor, privacy guardrails, and legacy fraud engine.

* **Backend Test Suite:** 55 / 55 tests passed (100% pass rate).
* **Application Startup & Health:** FastAPI starts cleanly on port 8000; `/api/health` returns HTTP 200 with verified evidence chain.
* **Audio Preprocessing & Canonical Convergence:** Both live microphone and upload paths converge to canonical `16,000 Hz, mono, float32 [-1.0, 1.0]` representations.
* **Privacy Compliance:** In-memory stream buffer management; zero raw-audio persistence to disk; zero logging of audio payloads.
* **Frontend Simulator & Dashboard:** Dashboard loads and functions cleanly. However, an **AudioWorklet module path resolution bug** was detected in `simulator.js` that causes an `AbortError` when initiating microphone capture from the browser UI.

---

## 2. Item-by-Item Verification

### Item 1: Backend Regression
* **Status:** **PASS**
* **Command:** `python -m pytest backend/tests -v`
* **Total Tests:** 55
* **Passed:** 55
* **Failed:** 0
* **Skipped:** 0
* **Execution Time:** 3.88s
* **Notes:** All 42 legacy tests and 13 audio/DSP gateway tests executed and passed without warnings or deprecation errors.

### Item 2: Application Startup & Imports
* **Status:** **PASS**
* **FastAPI Server:** Responding on `http://localhost:8000`
* **Health Check:** `GET /api/health` -> HTTP 200 (`{"status":"ok","chain_verified":true}`)
* **Root Endpoint:** `GET /` -> HTTP 200
* **Module Importability:** `schemas`, `audio_gateway`, `dsp_features`, and `main` import cleanly without runtime exceptions.

### Item 3: Live Microphone Path & AudioWorklet Ingestion
* **Status:** **FAIL**
* **Backend WebSocket Endpoint:** PASS (Correctly accepts 500ms chunks, buffers to 1000ms, and emits window telemetry).
* **Browser Worklet Ingestion:** FAIL (Browser fails to load AudioWorklet module when clicking "Start Microphone").
* **Exact Reproduction:**
  1. Open `http://localhost:8000/static/index.html` in browser.
  2. Click the **Start Microphone** button under the Live Microphone tab.
  3. Inspect Browser Console.
* **Affected Component:** `backend/app/static/js/simulator.js` (Line 946)
* **Error Message:** `AbortError: Unable to load a worklet's module.`
* **Severity:** **Medium**
* **Root Cause:** `simulator.js` uses a relative path:
  `await audioContext.audioWorklet.addModule('static/js/audio-processor.js');`
  Because the browser is serving `http://localhost:8000/static/index.html`, this relative path resolves to `http://localhost:8000/static/static/js/audio-processor.js`, returning HTTP 404.
* **Recommended Fix:** Change `'static/js/audio-processor.js'` to `'/static/js/audio-processor.js'` or `'js/audio-processor.js'` in `backend/app/static/js/simulator.js:946`.

### Item 4: Upload Path & Audio Formats
* **Status:** **PASS**
* **Supported Formats Verified:**
  * WAV (16 kHz, 16-bit PCM Mono): Processed -> HTTP 200 (`duration_sec: 1.0`)
  * WAV (44.1 kHz, 16-bit PCM Stereo): Resampled to 16 kHz Mono -> HTTP 200 (`duration_sec: 1.5`)
  * FLAC (Lossless): Decoded & resampled -> HTTP 200 (`duration_sec: 1.0`)
  * OGG: Decoded & resampled -> HTTP 200 (`duration_sec: 1.0`)
* **Negative & Edge-Case Robustness Verified:**
  * Unsupported extension (`.txt`): Safely rejected -> HTTP 400 (`Unsupported audio format: .txt`)
  * Corrupt audio binary: Safely rejected -> HTTP 400 (`Failed to decode audio format`)
  * Empty file (0 bytes): Safely rejected -> HTTP 400 (`Format not recognised`)
  * Oversized file (>25 MB): Safely rejected -> HTTP 413 (`Recording exceeds 25 MB limit`)

### Item 5: Canonical Audio Convergence
* **Status:** **PASS**
* **Sample Rate:** `16,000 Hz` strictly enforced across both streaming and upload pipelines.
* **Channels:** Single channel (Mono, `channels = 1`). Multi-channel arrays are averaged via `to_mono()`.
* **Data Type:** `numpy.float32` 1D array.
* **Amplitude Sanitization:** All values clamped to `[-1.0, 1.0]` with `NaN` and `Inf` replaced with safe finite floats (`np.nan_to_num`).
* **Source Agnosticism:** Downstream AI modules receive identical `CanonicalAudio` structures regardless of whether audio originated from the browser microphone or an uploaded call recording.

### Item 6: DSP Preprocessing Feature Extraction
* **Status:** **PASS**
* **Conversion & Normalization:** Int16 PCM bytes/arrays accurately mapped to float32 range.
* **Resampling:** Resamples from arbitrary rates (8kHz, 44.1kHz, 48kHz) to 16kHz via `scipy.signal.resample`.
* **VAD (Voice Activity Detection):** Accurately flags silence (`speech_ratio = 0.0`, `speech_present = False`) vs active audio (`speech_ratio > 0.05`, `speech_present = True`).
* **Quality Metrics:** Accurately computes RMS energy, peak amplitude, clipping rate (>5% threshold flags `quality_pass = False`), and SNR estimate in dB.
* **Spectral Features:** Accurately calculates spectral centroid, 85% spectral rolloff, and zero-crossing rate via `scipy.fft`.

### Item 7: Windowing & Transport-Analysis Decoupling
* **Status:** **PASS**
* **Transport Chunk:** 500 ms (8,000 samples @ 16kHz)
* **Analysis Window:** 1,000 ms (16,000 samples @ 16kHz)
* **Sliding Hop:** 500 ms (50% overlap)
* **Behavior:** Gateway buffers initial 500ms without emitting; upon receiving second 500ms chunk, emits Window 0 (1000.0 ms); upon third chunk, hops 500ms and emits Window 1 (1000.0 ms). Telemetry accurately reports `window_index` and `duration_ms = 1000.0`.

### Item 8: Privacy & Zero Raw-Audio Persistence
* **Status:** **PASS**
* **File System Inspection:** `data/recordings/` contains no persistent audio files.
* **In-Memory Streaming:** WebSocket PCM chunks are accumulated in a transient memory buffer and pruned on hop.
* **Session Cleanup:** On WebSocket disconnect, `audio_gateway.end_session(session_id)` is invoked, explicitly deleting the session state and clearing RAM.
* **Log & Serialization Safety:** No base64 audio strings or raw waveform arrays are serialized into `transactions.json`, `evidence_chain.json`, or terminal logs.

### Item 9: Legacy Parakh Regression
* **Status:** **PASS**
* **Transaction Scoring:** `POST /api/score` executes all risk rules (digital arrest, high-risk flags, emergency bonus, allow/verify/hold/block/cooling-off decisions).
* **Audit & Evidence:** Cryptographic SHA-256 evidence chain verification passes (`/api/evidence/chain/verify` -> `{"verified": true}`).
* **Operations Dashboard:** `dashboard.html` loads, queries `/api/stats`, `/api/alerts`, and `/api/transactions`, rendering risk distributions and ledger logs.
* **All 42 Legacy Unit Tests:** Continue to pass seamlessly.

### Item 10: Code Quality & Sanity
* **Status:** **PASS**
* No hardcoded mock outputs in audio gateway or DSP processing.
* Memory buffers bounded to 16,000 samples rolling window.
* Clean error handling on corrupt uploads and invalid inputs.
* Strong schema definitions via Pydantic with arbitrary type validation for ndarrays.

### Item 11: Model-Integration Readiness
* **Status:** **PASS**
* Pipeline successfully delivers 16kHz float32 canonical windows.
* Suitable for buffering into a 4-second (64,600 sample) FIFO queue for the planned AASIST-L deepfake model.
* Quality and VAD flags available to skip inference during silent or low-quality intervals.

---

## 3. Required Report Sections

### A. Backend Result
* **55 / 55 pytest tests passed in 3.88s.**
* All integration routes and endpoints functional.

### B. Browser Result
* Simulator (`index.html`) and Dashboard (`dashboard.html`) render correctly.
* No visual styling regressions.

### C. Microphone Result
* **Defect Found:** Browser fails to load the worklet processor module with `AbortError` due to incorrect relative URL in `simulator.js:946`.

### D. WebSocket Result
* Connection lifecycle (`/api/session/start` -> `/ws/audio/stream/{session_id}`) functions reliably.
* 500ms transport chunks cleanly aggregated into 1000ms rolling windows with telemetry feedback.
* Session cleaned from memory on socket termination.

### E. Upload Result
* WAV, FLAC, OGG supported.
* Corrupt, empty, oversized, and unsupported formats safely rejected with HTTP 400 / 413.

### F. Preprocessing Result
* Canonicalization, resampling, VAD, quality, and spectral feature extraction fully operational.

### G. Privacy Result
* 100% compliant with zero raw-audio disk retention policy.

### H. Regression Result
* Zero regressions against legacy UPI fraud engine, evidence store, or policy engine.

### I. Model-Integration Readiness Result
* Canonical data format and windowing architecture ready for downstream AASIST-L ONNX inference.

### J. Remaining Risks
1. **Frontend Worklet URL Resolution:** Must be fixed by updating `simulator.js` to use `'/static/js/audio-processor.js'` before end-to-end browser microphone demos can function.
2. **First-Window Cold Start for Model:** AASIST-L requires 4 seconds of audio; warm-up zero-padding must be handled gracefully in the upcoming voice intelligence module.

---

CHECKPOINT 2:
FAIL
