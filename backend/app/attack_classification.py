from typing import Dict, Any, List, Optional
from .schemas import AttackType, AttackClassificationResult, EvidenceItem, VoiceImpersonationContext
from .risk_engine import RiskResult
from .conversation_analysis import parse_transcript, _scan_cues, _detect_lang

class AttackClassifier:
    def __init__(self):
        pass

    def classify(self, ctx: VoiceImpersonationContext, risk: RiskResult, analysis: Optional[Dict[str, Any]] = None) -> AttackClassificationResult:
        evidence = []
        secondary = []
        
        # 1. Gather signals
        deepfake_prob = 0.0
        if ctx.deepfake_result and ctx.deepfake_result.spoof_score is not None:
            deepfake_prob = ctx.deepfake_result.spoof_score
            evidence.append(EvidenceItem(signal="deepfake", value=deepfake_prob, reason=f"Deepfake spoof score: {deepfake_prob:.2f}"))

        speaker_mismatch = 0.0
        if ctx.speaker_result and ctx.speaker_result.verification_status.value == "mismatch":
            sim = ctx.speaker_result.cosine_similarity if ctx.speaker_result.cosine_similarity is not None else 0.0
            speaker_mismatch = max(0.0, 1.0 - sim)
            evidence.append(EvidenceItem(signal="speaker_mismatch", value=speaker_mismatch, reason=f"Speaker mismatch (sim: {sim:.2f})"))
        elif ctx.speaker_result and ctx.speaker_result.verification_status.value == "no_profile":
             # We can't definitively say mismatch if there's no profile, but for some attacks, impersonation relies on mismatch.
             # We will leave speaker_mismatch as 0.0 to avoid false positives for impersonator, but context can override.
             pass

        # 2. Extract conversation cues
        cues_found = set()
        if ctx.text_context:
            parsed = parse_transcript(ctx.text_context)
            if parsed:
                # determine language
                for t in parsed:
                    lang = _detect_lang(t["text"])
                    cues = _scan_cues(t["text"], lang)
                    for cat in cues:
                        cues_found.add(cat)
                
                evidence.append(EvidenceItem(signal="conversation", value=1.0, reason=f"Detected NLP cues: {', '.join(cues_found)}"))

        is_voice_cloned = deepfake_prob >= 0.6
        is_human_impersonator = not is_voice_cloned and speaker_mismatch >= 0.5
        
        has_authority = "authority" in cues_found
        has_credential = "credential" in cues_found
        has_payment = "payment_demand" in cues_found
        has_urgency = "pressure" in cues_found
        has_relative = "relative" in cues_found
        has_fear = "fear" in cues_found

        if is_voice_cloned:
            secondary.append("VOICE_CLONING_DETECTED")
        if has_urgency:
            secondary.append("HIGH_URGENCY")
        if has_credential:
            secondary.append("OTP_CREDENTIAL_REQUEST")

        primary_type = AttackType.GENUINE_CALL
        conf = "high"

        # 3. Rule evaluation in priority order
        if has_authority and has_fear and has_payment:
            primary_type = AttackType.DIGITAL_ARREST
        elif has_authority and (has_credential or has_payment):
            # could be bank officer or executive
            if has_credential:
                primary_type = AttackType.BANK_OFFICER_IMPERSONATION
            else:
                primary_type = AttackType.EXECUTIVE_IMPERSONATION
        elif has_relative and has_payment:
            primary_type = AttackType.FAMILY_EMERGENCY
        elif has_credential:
            primary_type = AttackType.OTP_CREDENTIAL_SCAM
        elif is_voice_cloned and (has_payment or has_urgency or has_fear):
            primary_type = AttackType.VOICE_CLONE_SOCIAL_ENGINEERING
        elif is_voice_cloned:
            primary_type = AttackType.VOICE_CLONING
        elif is_human_impersonator:
            primary_type = AttackType.HUMAN_IMPERSONATION
        elif risk.score >= 50.0:
            primary_type = AttackType.UNKNOWN_SUSPICIOUS
            conf = "low"
        else:
            primary_type = AttackType.GENUINE_CALL

        return AttackClassificationResult(
            primary_attack_type=primary_type,
            secondary_indicators=secondary,
            classification_confidence=conf,
            evidence=evidence
        )
