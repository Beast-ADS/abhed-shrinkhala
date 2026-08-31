from typing import Dict, Any, List, Optional
from app.schemas import (
    InterventionState,
    SensitiveActionCategory,
    VerificationMethod,
    InterventionRequest,
    InterventionResponse,
    AttackType
)

class InterventionEngine:
    """
    Engine to convert Risk Engine results and Attack Classifications
    into proportional security responses.
    """

    def __init__(self, policy: Optional[Dict[str, Any]] = None):
        self.policy = policy or {}

    def evaluate_action(
        self,
        risk_score: float,
        risk_level: str,
        attack_type: Optional[str],
        request: InterventionRequest,
        current_state: str = "normal"
    ) -> InterventionResponse:
        
        # Effective policy calculation
        effective_policy = dict(self.policy)
        if request.policy_override:
            effective_policy.update(request.policy_override)

        critical_action_target = effective_policy.get("critical_action", "blocked")
        critical_state = InterventionState.escalated if critical_action_target == "escalated" else InterventionState.blocked

        # 1. Check if user is canceling
        if request.user_action == "cancel":
            return InterventionResponse(
                allowed=False,
                intervention_state=InterventionState.cancelled,
                recommended_action="Operation cancelled by user.",
                risk_level=risk_level,
                risk_score=risk_score,
                reason="User explicitly cancelled the action."
            )

        # 2. Check if user failed secondary verification
        if request.user_action == "fail_verification":
            return InterventionResponse(
                allowed=False,
                intervention_state=critical_state,
                recommended_action="Verification failed. Sensitive action blocked.",
                risk_level=risk_level,
                risk_score=risk_score,
                reason="Secondary verification attempt failed."
            )

        # 3. Check if a valid verification was supplied to clear a step-up
        if current_state == InterventionState.step_up_pending and request.verification_result and request.verification_result != VerificationMethod.none:
            return InterventionResponse(
                allowed=True,
                intervention_state=InterventionState.verified,
                recommended_action="Verification successful. Proceed with caution.",
                risk_level=risk_level,
                risk_score=risk_score,
                reason="Secondary verification passed."
            )
            
        # 4. Check current state block
        if current_state in (InterventionState.blocked, InterventionState.escalated, InterventionState.cancelled):
            return InterventionResponse(
                allowed=False,
                intervention_state=InterventionState(current_state),
                recommended_action="Action is blocked.",
                risk_level=risk_level,
                risk_score=risk_score,
                reason=f"Session is already in {current_state} state."
            )

        # 5. Attack-Specific overrides
        attack = AttackType(attack_type) if attack_type else AttackType.GENUINE_CALL
        action = request.requested_action

        is_sensitive = action != SensitiveActionCategory.none
        is_financial = action in (SensitiveActionCategory.fund_transfer, SensitiveActionCategory.account_change, SensitiveActionCategory.generic_high_risk_request)
        is_credential = action in (SensitiveActionCategory.otp_request, SensitiveActionCategory.credential_request, SensitiveActionCategory.password_reset, SensitiveActionCategory.sensitive_information_disclosure)

        if risk_level in ("high", "critical") or risk_score >= 55.0:
            # Bank Officer + OTP / Credential
            if attack == AttackType.BANK_OFFICER_IMPERSONATION and is_credential:
                return self._block_escalate("Do not share OTP. Recommend official bank callback.", risk_level, risk_score, critical_state)
            
            # Executive + Transfer
            if attack == AttackType.EXECUTIVE_IMPERSONATION and is_financial:
                return self._block_escalate("Hold sensitive action. Verify using trusted executive contact method.", risk_level, risk_score, critical_state)
            
            # Digital Arrest
            if attack == AttackType.DIGITAL_ARREST:
                return self._block_escalate("Warn against payment. Recommend independent authority verification.", risk_level, risk_score, critical_state)

            # Family Emergency + Transfer
            if attack == AttackType.FAMILY_EMERGENCY and is_financial:
                return self._block_escalate("Recommend callback through known number. Do not transfer until verified.", risk_level, risk_score, critical_state)
                
            # Voice Clone Social Engineering
            if attack == AttackType.VOICE_CLONE_SOCIAL_ENGINEERING:
                if is_sensitive and (risk_level == "critical" or risk_score >= 75.0):
                    return self._block_escalate("Synthetic voice impersonation detected. Sensitive action blocked.", risk_level, risk_score, critical_state)
                return self._step_up("Synthetic voice characteristics detected. Secondary verification required.", risk_level, risk_score)

        # 6. General Risk Policy Mapping
        low_th = effective_policy.get("voice_thresholds", {}).get("medium", 30.0)
        high_th = effective_policy.get("voice_thresholds", {}).get("high", 55.0)
        crit_th = effective_policy.get("voice_thresholds", {}).get("critical", 75.0)

        if risk_score < low_th or risk_level == "low":
            return InterventionResponse(
                allowed=True,
                intervention_state=InterventionState.normal,
                recommended_action="Continue normally.",
                risk_level=risk_level,
                risk_score=risk_score,
                reason="Low risk detected."
            )

        elif risk_score < high_th or risk_level == "medium":
            return InterventionResponse(
                allowed=True,
                intervention_state=InterventionState.warning,
                recommended_action="Verify caller before sensitive action.",
                risk_level=risk_level,
                risk_score=risk_score,
                reason="Suspicious activity detected. Exercise caution."
            )

        elif risk_score < crit_th or risk_level == "high":
            if is_sensitive:
                return self._step_up("Secondary verification required before executing this request.", risk_level, risk_score)
            else:
                return InterventionResponse(
                    allowed=True,
                    intervention_state=InterventionState.warning,
                    recommended_action="High-risk call. Be extremely cautious.",
                    risk_level=risk_level,
                    risk_score=risk_score,
                    reason="High risk detected, but no sensitive action requested."
                )

        else: # Critical (>= crit_th or risk_level == "critical")
            if is_sensitive:
                return self._block_escalate("Potential voice impersonation attack detected. Do not execute the requested action until identity is independently verified.", risk_level, risk_score, critical_state)
            else:
                return self._step_up("Critical risk call. Secondary verification recommended.", risk_level, risk_score)

    def _block_escalate(self, recommendation: str, risk_level: str, risk_score: float, target_state: InterventionState = InterventionState.blocked) -> InterventionResponse:
        return InterventionResponse(
            allowed=False,
            intervention_state=target_state,
            recommended_action=recommendation,
            risk_level=risk_level,
            risk_score=risk_score,
            reason="Policy mandates blocking or escalating this sensitive action due to threat patterns."
        )

    def _step_up(self, recommendation: str, risk_level: str, risk_score: float) -> InterventionResponse:
        return InterventionResponse(
            allowed=False,
            intervention_state=InterventionState.step_up_pending,
            required_verification=[VerificationMethod.trusted_callback, VerificationMethod.otp, VerificationMethod.supervisor_approval],
            recommended_action=recommendation,
            risk_level=risk_level,
            risk_score=risk_score,
            reason="Secondary verification required per security policy."
        )

intervention_engine = InterventionEngine()
