# Human Impersonation Classification Policy Review

## 1. Current Classifier Logic
In `backend/app/attack_classification.py`, the `AttackClassifier.classify()` method gathers signals from the multi-modal intelligence stack:
- **Deepfake Probability:** $\text{deepfake\_prob} = \text{spoof\_score}$
- **Speaker Mismatch:** 
  $$\text{speaker\_mismatch} = \max(0.0, 1.0 - \text{cosine\_similarity}) \quad \text{if } \text{status} = \text{"mismatch"} \text{ else } 0.0$$
- **Classification Rule for Human Impersonator:**
  $$\text{is\_human\_impersonator} = \neg(\text{deepfake\_prob} \ge 0.60) \land (\text{speaker\_mismatch} \ge 0.50)$$

---

## 2. Current Threshold & Boundary Analysis
The `0.50` mismatch threshold translates directly to an ECAPA cosine similarity requirement of $\text{cosine\_similarity} \le 0.50$:
- **ECAPA Verification Threshold:** $\theta_{\text{verify}} = 0.65$
- **Impersonation Classification Boundary:** $\theta_{\text{classify}} = 0.50$ (i.e. $\text{mismatch} \ge 0.50$)

### Controlled Mismatch Boundary Test Results:
Using deterministic test fixtures, the classification behavior across the boundary is:

| Cosine Similarity | Speaker Mismatch ($1.0 - \text{sim}$) | Biometric Status | Primary Attack Classification | Rationale |
|:---|:---|:---|:---|:---|
| **0.6000** | 0.4000 | `mismatch` | `GENUINE_CALL` | Below 0.50 mismatch boundary |
| **0.5600** | 0.4400 | `mismatch` | `GENUINE_CALL` | Below 0.50 mismatch boundary |
| **0.5547** (Actual Asset) | 0.4453 | `mismatch` | `GENUINE_CALL` | Below 0.50 mismatch boundary |
| **0.5100** | 0.4900 | `mismatch` | `GENUINE_CALL` | Below 0.50 mismatch boundary |
| **0.5000** | 0.5000 | `mismatch` | `HUMAN_IMPERSONATION` | Reaches $\ge 0.50$ threshold |
| **0.4500** | 0.5500 | `mismatch` | `HUMAN_IMPERSONATION` | Clear biometric separation |
| **0.4000** | 0.6000 | `mismatch` | `HUMAN_IMPERSONATION` | Strong biometric separation |

---

## 3. Actual Recording Result
Evaluation of current `demo-human-impersonation-01.wav`:
- **AASIST Deepfake Spoof Score:** `0.000136` (99.99% genuine human speech)
- **ECAPA Cosine Similarity:** `0.5547` (Verification threshold = $0.6500$)
- **ECAPA Decision:** `is_match = False`, `verification_status = "mismatch"`
- **Speaker Mismatch Value:** $1.0 - 0.5547 = \mathbf{0.4453}$
- **Conversational Context:** Detected NLP pressure & payment cues ($0.30$)
- **Risk Score:** `20.39` (`low`)
- **Attack Classification:** `GENUINE_CALL` (Secondary: `HIGH_URGENCY`)
- **Policy Intervention:** `allow` (`normal`)

---

## 4. Risk Engine Interaction
The Risk Engine and the Attack Classifier operate with complementary, distinct objectives:
1. **Continuous Risk Gating:** The Risk Engine calculates continuous risk by directly scaling the mismatch penalty:
   $$\text{Risk}_{\text{speaker}} = \text{speaker\_mismatch} \times 0.30 \times 100 = 0.4453 \times 30 = \mathbf{13.36}$$
2. **Discrete Attack Categorization:** The Attack Classifier reserves the categorical label `HUMAN_IMPERSONATION` for high-confidence identity theft cases where the biometric distance is decisive ($\text{mismatch} \ge 0.50$). In the intermediate zone ($0.35 \le \text{mismatch} < 0.50$, or $0.50 < \text{sim} \le 0.65$), the engine raises risk and logs the `mismatch` status while avoiding a hard attack escalation.

---

## 5. Security Interpretation
- **Is 0.4453 mismatch meaningful identity evidence?**
  Yes. In standard speaker verification architectures (ECAPA-TDNN), a cosine similarity of $0.5547$ vs an enrollment baseline threshold of $0.6500$ definitively rejects the claimed speaker (`mismatch`).
- **Should the system automatically classify every mismatch as an active attack?**
  In banking environments, acoustic mismatch can result from acoustic channel degradation, illness, or background noise. The $0.50$ classification threshold acts as a safety buffer against premature attack categorization when overall risk remains low.

---

## 6. Demo Suitability
For the Internal Hackathon:
- The system correctly exposes `verification_status = mismatch` and `is_match = False` in the live API response and UI summary dashboard.
- The AASIST anti-spoofing engine proves that the caller is speaking with natural human voice ($0.0001$ spoof score), isolating human identity theft from AI deepfakes.
- The UI visibly presents the identity mismatch signal.

---

## 7. Recommendation

**DEMO CAN PROCEED WITH MISMATCH EVIDENCE**

### Rationale:
The existing production architecture is functioning consistently as designed:
1. It rejects the claimed speaker biometrically (`verification_status = mismatch`).
2. It assigns appropriate risk weight ($13.36$) to the mismatch.
3. It confirms natural human voice ($99.99\%$ genuine).
4. For presentation in the Internal Hackathon, the demonstration should highlight the biometric mismatch evidence in the telemetry and dashboard rather than forcing an artificial classifier threshold change.
