# Demo Audio Inventory

This document provides a comprehensive inventory of all speech audio recordings present in the repository and local workspace, their properties, format, duration, audio quality, and suitability for the Internal Hackathon Demo scenarios.

## Discovered Audio Files

| File Path | Format | Duration | Sample Rate | Channels | Size (Bytes) | Speech Present | SNR (dB) | Quality Pass | Suitable Scenario | Privacy / Sensitivity |
|:---|:---|:---|:---|:---|:---|:---|:---|:---|:---|:---|
| `backend/demo_assets/audio/demo-genuine-01.wav` | WAV (PCM_16) | 20.00s | 16,000 Hz | 1 (Mono) | 640,044 | YES | 73.7 dB | YES | `demo-genuine-01` (Genuine Call) | Public test voice |
| `backend/demo_assets/audio/demo-human-impersonation-01.wav` | WAV (PCM_16) | 15.28s | 16,000 Hz | 1 (Mono) | 489,050 | YES | 109.4 dB | YES | `demo-human-impersonation-01` (Human Impersonation) | Scripted test voice |
| `backend/demo_assets/audio/demo-digital-arrest-01.wav` | WAV (PCM_16) | 7.89s | 16,000 Hz | 1 (Mono) | 252,626 | YES | 104.3 dB | YES | `demo-digital-arrest-01` (Digital Arrest) | Scripted test voice |
| `backend/demo_assets/audio/HR audio English Conversation for Job [DumhVY7n56U].mp3` | MP3 (MPEG Layer 3) | 59.74s | 44,100 Hz | 2 (Stereo) | 442,471 | YES | 106.8 dB | YES | Long-form background reference | Public interview sample |
| `scratch/real_speech.wav` | WAV (PCM_16) | 10.00s | 44,100 Hz | 2 (Stereo) | 1,764,044 | YES | 73.7 dB | YES | Source raw capture | Public test recording |
| `scratch/genuine_speech_20s.wav` | WAV (PCM_16) | 20.00s | 16,000 Hz | 1 (Mono) | 640,044 | YES | 73.7 dB | YES | Source for `demo-genuine-01.wav` | Public test recording |
| `scratch/test_speech.wav` | WAV (PCM_16) | 5.00s | 16,000 Hz | 1 (Mono) | 160,044 | YES | 0.2 dB | YES | Low-SNR DSP benchmark | Synthetic test signal |

---

## Scenario Assignment Summary

- **`demo-genuine-01` (Genuine Call):** Assigned `backend/demo_assets/audio/demo-genuine-01.wav`. Validated through AASIST ($\text{spoof} = 0.000098$), ECAPA ($\text{verified}$), DSP Quality (Pass, SNR 73.7 dB). Status: **AVAILABLE**.
- **`demo-human-impersonation-01` (Human Impersonation):** Assigned `backend/demo_assets/audio/demo-human-impersonation-01.wav`. Validated through AASIST ($\text{spoof} = 0.000136$), ECAPA ($\text{mismatch}$, $\text{sim} = 0.5547$). Status: **AVAILABLE**.
- **`demo-digital-arrest-01` (Digital Arrest):** Assigned `backend/demo_assets/audio/demo-digital-arrest-01.wav`. Validated through AASIST ($\text{spoof} = 0.0277$), NLP Context ($\text{DIGITAL\_ARREST}$ threat, $97\%$ confidence). Status: **AVAILABLE**.
- **Remaining 7 Scenarios:** Accurately marked as **MISSING** with full recording specifications documented in the production plan.
