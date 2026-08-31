from pydantic import BaseModel, Field
from typing import Optional, List, Dict, Any, Union
import numpy as np
from enum import Enum


class CallType(str, Enum):
    phone = "phone"
    video = "video"
    none = "none"


class CallStatus(str, Enum):
    active = "active"
    ended_60s = "ended_within_60s"
    none = "none"


class AudioSessionStatus(str, Enum):
    initialized = "initialized"
    active = "active"
    completed = "completed"
    error = "error"


class InterventionState(str, Enum):
    normal = "normal"
    warning = "warning"
    step_up_pending = "step_up_pending"
    verified = "verified"
    blocked = "blocked"
    escalated = "escalated"
    cancelled = "cancelled"


class SensitiveActionCategory(str, Enum):
    fund_transfer = "fund_transfer"
    otp_request = "otp_request"
    credential_request = "credential_request"
    password_reset = "password_reset"
    privileged_approval = "privileged_approval"
    sensitive_information_disclosure = "sensitive_information_disclosure"
    account_change = "account_change"
    generic_high_risk_request = "generic_high_risk_request"
    none = "none"


class VerificationMethod(str, Enum):
    trusted_callback = "trusted_callback"
    registered_contact = "registered_contact"
    otp = "otp"
    supervisor_approval = "supervisor_approval"
    known_channel_verification = "known_channel_verification"
    none = "none"


class DeviceContext(BaseModel):
    device_changed: bool = Field(default=False, description="New device used in last 24h")
    rooted_or_emulator: bool = Field(default=False)
    app_session_count_24h: Optional[int] = Field(default=None, ge=0)
    location_change_km: Optional[float] = Field(default=0.0, ge=0.0)


class CallContext(BaseModel):
    call_type: CallType = CallType.none
    call_status: CallStatus = CallStatus.none
    screen_share_active: bool = False
    caller_number_not_in_contacts: bool = False
    call_duration_sec: Optional[float] = Field(default=None, ge=0.0)


class VoiceRisk(BaseModel):
    acoustic_clone_probability: Optional[float] = Field(default=None, ge=0.0, le=1.0)
    model_confidence: Optional[float] = Field(default=None, ge=0.0, le=1.0)
    sample_duration_sec: Optional[float] = Field(default=None, ge=0.0)


class TransactionContext(BaseModel):
    amount: float = Field(..., gt=0)
    amount_confidence: float = Field(1.0, ge=0.0, le=1.0)
    beneficiary_added_days_ago: Optional[float] = Field(default=None, ge=0.0)
    is_new_beneficiary: bool = False
    beneficiary_previous_tx_count: int = Field(0, ge=0)
    balance_after_tx: float = Field(0.0, ge=0.0)
    account_balance: float = Field(0.0, ge=0.0)
    txn_amount_30d_avg: Optional[float] = Field(default=None, gt=0)
    txn_amount_30d_max: Optional[float] = Field(default=None, gt=0)
    txn_count_last_1h: int = Field(0, ge=0)
    unusual_hour: bool = False
    app_in_foreground: bool = True


class UserContext(BaseModel):
    user_id: str
    age: Optional[int] = Field(default=None, ge=18, le=120)
    flagged_vulnerable: bool = False
    history_payment_fail_30d: int = Field(0, ge=0)


class ScoreRequest(BaseModel):
    transaction: TransactionContext
    user: UserContext
    call: CallContext = CallContext()
    device: DeviceContext = DeviceContext()
    voice: VoiceRisk = VoiceRisk()
    urgency_text: Optional[str] = Field(default=None, max_length=2000)
    transcript_turns: Optional[List[Any]] = Field(default=None, description="Call transcript turns for the AI-agent (LLM) analysis")
    use_llm: bool = Field(default=False, description="Ask the configured AI agent (LLM) to review the whole situation")
    policy: Optional[Dict[str, Any]] = None


class OverrideRequest(BaseModel):
    txn_id: str
    override_to: str = Field(..., pattern="^(low|medium|high|critical)$")
    reason: str = Field(..., min_length=5, max_length=500)
    verified_via_otp: bool = False
    verified_via_trusted_contact: bool = False
    operator_id: Optional[str] = None


class FeedbackRequest(BaseModel):
    txn_id: str
    rating: int = Field(..., ge=1, le=5)
    label: Optional[str] = Field(default=None, pattern="^(fraud|false_positive|unclear)$")
    comment: Optional[str] = Field(default=None, max_length=1000)


class ProceedRequest(BaseModel):
    txn_id: str
    verification_method: Optional[str] = Field(default=None, pattern="^(none|otp|trusted_contact|cooling_off_accept)$")


class CancelRequest(BaseModel):
    txn_id: str


class Decision(BaseModel):
    action: str
    risk_level: str
    risk_score: float
    hold_hours: float = 0.0
    steps: List[Dict[str, Any]] = []
    messages: Dict[str, str] = {}
    verified: bool = False


class ScoreResponse(BaseModel):
    txn_id: str
    risk_score: float
    risk_level: str
    decision: Decision
    feature_breakdown: List[Dict[str, Any]]
    explanation: List[str]
    warnings: List[str]
    hold_hours: float
    intervention_required: bool
    evidence_id: Optional[str] = None
    bank_alert_id: Optional[str] = None
    llm_opinion: Optional[Dict[str, Any]] = None


class InterventionRequest(BaseModel):
    session_id: str
    requested_action: SensitiveActionCategory = SensitiveActionCategory.none
    user_action: Optional[str] = None
    verification_result: Optional[VerificationMethod] = None
    policy_override: Optional[Dict[str, Any]] = None


class InterventionResponse(BaseModel):
    allowed: bool
    intervention_state: InterventionState
    required_verification: Optional[List[VerificationMethod]] = None
    recommended_action: str
    risk_level: str
    risk_score: float
    reason: str


class SessionStartRequest(BaseModel):
    caller_id: str
    callee_id: str
    claimed_speaker_id: str
    channel: str
    context: Dict[str, Any] = {}
    policy_profile: str = "default"


class SessionStartResponse(BaseModel):
    session_id: str
    status: AudioSessionStatus
    ws_stream_url: str
    claimed_speaker_enrolled: bool = False
    created_at: str
    audio_spec: Dict[str, Any]

class DetectorStatus(str, Enum):
    warming_up = "warming_up"
    skipped_silence = "skipped_silence"
    skipped_quality = "skipped_quality"
    analyzed = "analyzed"
    error = "error"

class DeepfakeResult(BaseModel):
    detector_status: DetectorStatus
    spoof_score: Optional[float] = None
    smoothed_spoof_score: Optional[float] = None
    genuine_score: Optional[float] = None
    model_name: str = "AASIST-L (ONNX)"
    inference_latency_ms: Optional[float] = None

class QualityMetrics(BaseModel):
    duration_seconds: float
    sample_rate_hz: int
    channels: int
    rms_energy: float
    peak_amplitude: float
    clipping_rate: float
    snr_estimate_db: float
    quality_pass: bool

class VadMetrics(BaseModel):
    speech_present: bool
    speech_ratio: float
    silence_ratio: float

class SpectralFeatures(BaseModel):
    spectral_centroid: float = 0.0
    spectral_centroid_hz: float = 0.0
    spectral_rolloff: float = 0.0
    spectral_rolloff_hz: float = 0.0
    spectral_flux: float = 0.0
    zero_crossing_rate: float = 0.0
    hf_energy_ratio: float = 0.0
    hf_energy_ratio_above_4khz: float = 0.0
    mfcc_summary: Optional[List[float]] = None
    mfcc_distance_from_baseline: Optional[float] = None


class ProsodyFeatures(BaseModel):
    f0_mean_hz: Optional[float] = None
    f0_variance: Optional[float] = None
    pitch_stability_score: Optional[float] = None
    jitter: Optional[float] = None
    jitter_local: Optional[float] = None
    shimmer: Optional[float] = None
    shimmer_local: Optional[float] = None
    speaking_rate: Optional[float] = None
    speaking_rate_syllables_per_sec: Optional[float] = None
    pause_count: int = 0
    unnatural_pause_count: int = 0
    energy_dynamic_range_db: float = 0.0
    prosody_anomaly_score: Optional[float] = None


class CanonicalAudio(BaseModel):
    session_id: Optional[str] = None
    window_index: int = 0
    sample_rate_hz: int = 16000
    channels: int = 1
    pcm_data: Any  # np.ndarray (float32)
    duration_ms: float
    window_start_ms: float = 0.0
    window_end_ms: float = 0.0
    quality: QualityMetrics
    vad: VadMetrics
    spectral: SpectralFeatures
    prosody: Optional[ProsodyFeatures] = None
    source_type: str = "unknown"

    model_config = {"arbitrary_types_allowed": True}

class VerificationStatus(str, Enum):
    verified = "verified"
    mismatch = "mismatch"
    insufficient_quality = "insufficient_quality"
    no_profile = "no_profile"


class SpeakerVerificationResult(BaseModel):
    claimed_speaker_id: str
    enrolled_profile_available: bool
    cosine_similarity: Optional[float] = None
    verification_threshold: float = 0.65
    is_match: bool = False
    model_name: str = "ECAPA-TDNN (ONNX)"
    embedding_dimensions: int = 192
    inference_latency_ms: float = 0.0
    verification_status: VerificationStatus


class SpeakerProfile(BaseModel):
    profile_id: str
    speaker_id: str
    speaker_name: str
    embedding: Any  # np.ndarray
    embedding_model: str = "ECAPA-TDNN (ONNX)"
    embedding_dimensions: int = 192
    sample_duration_sec: float
    audio_quality: QualityMetrics
    enrollment_timestamp: float
    consent_confirmed: bool
    status: str = "active"

    model_config = {"arbitrary_types_allowed": True}


class VoiceImpersonationContext(BaseModel):
    session_id: str
    deepfake_result: Optional[DeepfakeResult] = None
    speaker_result: Optional[SpeakerVerificationResult] = None
    prosody_features: Optional[ProsodyFeatures] = None
    spectral_features: Optional[SpectralFeatures] = None
    text_context: Optional[str] = None


class AudioSessionState(BaseModel):
    session_id: str
    status: AudioSessionStatus
    source_type: str  # "microphone" or "upload"
    created_at: float
    buffer: Any  # bytearray or np.ndarray
    window_index: int = 0
    start_time_ms: float = 0.0

    model_config = {"arbitrary_types_allowed": True}


class AttackType(str, Enum):
    GENUINE_CALL = "GENUINE_CALL"
    VOICE_CLONING = "VOICE_CLONING"
    HUMAN_IMPERSONATION = "HUMAN_IMPERSONATION"
    BANK_OFFICER_IMPERSONATION = "BANK_OFFICER_IMPERSONATION"
    DIGITAL_ARREST = "DIGITAL_ARREST"
    FAMILY_EMERGENCY = "FAMILY_EMERGENCY"
    EXECUTIVE_IMPERSONATION = "EXECUTIVE_IMPERSONATION"
    OTP_CREDENTIAL_SCAM = "OTP_CREDENTIAL_SCAM"
    VOICE_CLONE_SOCIAL_ENGINEERING = "VOICE_CLONE_SOCIAL_ENGINEERING"
    UNKNOWN_SUSPICIOUS = "UNKNOWN_SUSPICIOUS"


class EvidenceItem(BaseModel):
    signal: str
    value: float
    reason: str


class AttackClassificationResult(BaseModel):
    primary_attack_type: AttackType
    secondary_indicators: List[str] = Field(default_factory=list)
    confidence: Optional[float] = None
    classification_confidence: Optional[str] = None
    evidence: List[EvidenceItem] = Field(default_factory=list)


# MongoDB Persistence Models

class SpeakerDB(BaseModel):
    speaker_id: str
    organization_id: Optional[str] = None
    full_name: Optional[str] = None
    phone_number_hash: Optional[str] = None
    enrollment_status: str = "enrolled"
    consent_record: Optional[Dict[str, Any]] = None
    created_at: str
    updated_at: str

class SpeakerProfileDB(BaseModel):
    profile_id: str
    speaker_id: str
    embedding_model: str
    vector_dimensions: int
    embedding_vector: List[float]
    baseline_prosody: Optional[Dict[str, float]] = None
    sample_duration_seconds: float
    sample_snr_db: float
    status: str = "active"
    created_at: str
    revoked_at: Optional[str] = None

class SessionDB(BaseModel):
    session_id: str
    caller_id: Optional[str] = None
    callee_id: Optional[str] = None
    claimed_speaker_id: Optional[str] = None
    channel: str = "telecom_voip"
    status: str = "active"
    max_risk_score: float = 0.0
    peak_risk_level: str = "low"
    threat_state: Optional[str] = None
    intervention_state: Optional[str] = None
    context: Optional[Dict[str, Any]] = None
    started_at: str
    ended_at: Optional[str] = None
    total_duration_sec: float = 0.0
    total_windows_analyzed: int = 0

class VoiceAnalysisDB(BaseModel):
    session_id: str
    window_index: int
    window_start_ms: int
    window_end_ms: int
    vad_active: bool
    deepfake: Optional[Dict[str, Any]] = None
    speaker_verification: Optional[Dict[str, Any]] = None
    prosody: Optional[Dict[str, Any]] = None
    spectral: Optional[Dict[str, Any]] = None
    created_at: str

class RiskEventDB(BaseModel):
    event_id: str
    session_id: str
    timestamp: str
    risk_score: float
    risk_level: str
    threat_state: Optional[str] = None
    decision_action: str
    feature_contributions: List[Dict[str, Any]]
    explanations: List[str]

class AlertDB(BaseModel):
    alert_id: str
    session_id: str
    event_type: str
    risk_level: str
    risk_score: float
    summary: str
    payload: Dict[str, Any]
    signature: str
    hmac_key_id: str
    delivery_status: str
    delivered_at: str

class AuditEventDB(BaseModel):
    entry_id: str
    session_id: Optional[str] = None
    entry_type: str
    timestamp: str
    actor: str
    payload: Dict[str, Any]
    prev_hash: str
    hash: str

class PolicyDB(BaseModel):
    policy_name: str
    is_default: bool = False
    weights: Dict[str, float]
    thresholds: Dict[str, float]
    speaker_verification_threshold: float
    voice_cloning_sensitivity: float
    updated_at: str
