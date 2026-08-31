# AASIST-L Model Contract

This document defines the strict model contract for the `aasist-l.onnx` inference pipeline. It is critical that all engineers respect this semantic mapping to prevent false-positive anomaly detections and ensure the Risk Engine receives accurate biometric evidence.

## Model Identity
- **File:** `backend/models/aasist-l.onnx`
- **Architecture:** AASIST-L (Audio Anti-Spoofing using Integrated Spectro-Temporal Graph Attention Networks - Light)
- **Source:** SpeechAntiSpoofingBenchmarks / ASVspoof 2019 LA protocol
- **Input Shape:** `(1, 64600)` - Float32 PCM arrays (16kHz mono)
- **Output Shape:** `(1, 2)` - Raw Logits

## Output Semantics & Class Mapping
The model was trained such that the first output logit corresponds to the genuine / bona fide class, and the second corresponds to the deepfake / spoofed class.

- **Class 0 (Index 0):** `BONA_FIDE` / `GENUINE`
- **Class 1 (Index 1):** `SPOOF` / `SYNTHETIC`

## Inference Interpretation
After passing the raw output through a softmax function, the resulting probabilities must be mapped strictly as follows:

```python
# Assuming probs is the 1D array resulting from softmax(logits[0])
genuine_prob = float(probs[0])
spoof_prob = float(probs[1])
```

## Example Outputs
**Scenario A: Authentic Human Speech**
- Raw Logits: `[[1.7098, -1.3964]]`
- Softmax Probabilities: `[0.9571, 0.0429]`
- Interpretation: 95.71% Genuine, 4.29% Spoof (Low Risk)

**Scenario B: Synthetic/Deepfake Voice**
- Raw Logits: `[[-3.1000, 3.5000]]`
- Softmax Probabilities: `[0.0013, 0.9987]`
- Interpretation: 0.13% Genuine, 99.87% Spoof (Critical Risk)

## Note on History
In previous versions prior to Hotfix 16C, the class mapping was incorrectly inverted in `backend/app/voice_intelligence.py`, assigning index 0 to `spoof_prob`. This caused 100% of authentic human speech to be incorrectly flagged as highly synthetic, triggering false-positive `VOICE_CLONING` attack responses. This contract permanently enforces the correct mapping.
