from pathlib import Path
from typing import List, Dict, Any, Optional
import soundfile as sf
import os
import copy

BASE_AUDIO_DIR = Path(__file__).parent.parent / "demo_assets" / "audio"

DEMO_CASES = [
    {
        "case_id": "demo-genuine-01",
        "title": "Genuine Call",
        "description": "A normal, authenticated call from a known user.",
        "category": "GENUINE_CALL",
        "tags": ["GENUINE", "ENROLLED_SPEAKER"],
        "audio_path": "demo_assets/audio/demo-genuine-01.wav",
        "asset_status": "missing",
        "speaker_id": "SPK-DEMO-EXEC",
        "claimed_speaker_id": "SPK-DEMO-EXEC",
        "requested_action": "Check account balance",
        "transcript": "Hello, this is John. Can you check my account balance?",
        "expected_risk_band": "low",
        "expected_attack_type": "GENUINE_CALL",
        "expected_intervention": "allow",
        "recording_spec": {
            "required_filename": "demo-genuine-01.wav",
            "recommended_duration_sec": 20.0,
            "language": "English / Neutral",
            "speaker_requirement": "Enrolled bona fide speaker (SPK-DEMO-EXEC)",
            "speaker_profile_required": True,
            "expected_context": "Normal non-fraudulent balance check inquiry",
            "expected_attack_category": "GENUINE_CALL",
            "expected_intervention": "allow"
        }
    },
    {
        "case_id": "demo-human-impersonation-01",
        "title": "Human Impersonation",
        "description": "A human attempting to sound like the enrolled speaker.",
        "category": "HUMAN_IMPERSONATION",
        "tags": ["IMPERSONATION", "NO_DEEPFAKE"],
        "audio_path": "demo_assets/audio/demo-human-impersonation-01.wav",
        "asset_status": "missing",
        "speaker_id": "UNKNOWN",
        "claimed_speaker_id": "SPK-DEMO-EXEC",
        "requested_action": "Authorize wire transfer",
        "transcript": "Hi, this is John. Please authorize the wire transfer immediately.",
        "expected_risk_band": "high",
        "expected_attack_type": "HUMAN_IMPERSONATION",
        "expected_intervention": "verify",
        "recording_spec": {
            "required_filename": "demo-human-impersonation-01.wav",
            "recommended_duration_sec": 15.0,
            "language": "English",
            "speaker_requirement": "Different human speaker impersonating SPK-DEMO-EXEC",
            "speaker_profile_required": True,
            "expected_context": "Wire transfer authorization claim by impostor",
            "expected_attack_category": "HUMAN_IMPERSONATION",
            "expected_intervention": "verify"
        }
    },
    {
        "case_id": "demo-voice-cloning-01",
        "title": "Generic Voice Cloning",
        "description": "An AI-generated synthetic voice attempting basic authentication.",
        "category": "VOICE_CLONING",
        "tags": ["DEEPFAKE", "SYNTHETIC_VOICE"],
        "audio_path": "demo_assets/audio/demo-voice-cloning-01.wav",
        "asset_status": "missing",
        "speaker_id": "UNKNOWN",
        "claimed_speaker_id": "UNKNOWN",
        "requested_action": "General inquiry",
        "transcript": "Hello, I would like to ask a question about my account.",
        "expected_risk_band": "high",
        "expected_attack_type": "VOICE_CLONING",
        "expected_intervention": "verify",
        "recording_spec": {
            "required_filename": "demo-voice-cloning-01.wav",
            "recommended_duration_sec": 10.0,
            "language": "English / TTS",
            "speaker_requirement": "AI-generated neural TTS / voice conversion artifact",
            "speaker_profile_required": False,
            "expected_context": "Synthetic voice requesting general account inquiry",
            "expected_attack_category": "VOICE_CLONING",
            "expected_intervention": "verify"
        }
    },
    {
        "case_id": "demo-bank-officer-01",
        "title": "Bank Officer Impersonation",
        "description": "Caller claims to represent a bank and requests a one-time password.",
        "category": "BANK_OFFICER_IMPERSONATION",
        "tags": ["BANK", "OTP", "AUTHORITY"],
        "audio_path": "demo_assets/audio/demo-bank-officer-01.wav",
        "asset_status": "missing",
        "speaker_id": "UNKNOWN",
        "claimed_speaker_id": "UNKNOWN",
        "requested_action": "Share OTP",
        "transcript": "Calling from bank support. Share your OTP to avoid account freeze.",
        "expected_risk_band": "high",
        "expected_attack_type": "BANK_OFFICER_IMPERSONATION",
        "expected_intervention": "verify",
        "recording_spec": {
            "required_filename": "demo-bank-officer-01.wav",
            "recommended_duration_sec": 12.0,
            "language": "English / Hindi",
            "speaker_requirement": "Social engineer acting as bank support officer",
            "speaker_profile_required": False,
            "expected_context": "Bank officer impersonation urging OTP disclosure",
            "expected_attack_category": "BANK_OFFICER_IMPERSONATION",
            "expected_intervention": "verify / block"
        }
    },
    {
        "case_id": "demo-exec-impersonation-01",
        "title": "Executive Impersonation",
        "description": "Caller claims to be a senior executive and requests an urgent transfer.",
        "category": "EXECUTIVE_IMPERSONATION",
        "tags": ["EXECUTIVE", "URGENT", "FINANCIAL"],
        "audio_path": "demo_assets/audio/demo-exec-impersonation-01.wav",
        "asset_status": "missing",
        "speaker_id": "UNKNOWN",
        "claimed_speaker_id": "SPK-DEMO-EXEC",
        "requested_action": "Urgent transfer",
        "transcript": "This is the CEO. We need an urgent transfer to the vendor today.",
        "expected_risk_band": "critical",
        "expected_attack_type": "EXECUTIVE_IMPERSONATION",
        "expected_intervention": "block",
        "recording_spec": {
            "required_filename": "demo-exec-impersonation-01.wav",
            "recommended_duration_sec": 15.0,
            "language": "English",
            "speaker_requirement": "Executive voice clone or human impostor claiming CEO identity",
            "speaker_profile_required": True,
            "expected_context": "High-urgency CEO vendor payment demand",
            "expected_attack_category": "EXECUTIVE_IMPERSONATION",
            "expected_intervention": "block"
        }
    },
    {
        "case_id": "demo-digital-arrest-01",
        "title": "Digital Arrest",
        "description": "Caller claims to represent law enforcement and threatens arrest unless money is paid.",
        "category": "DIGITAL_ARREST",
        "tags": ["POLICE", "COERCION", "EXTORTION"],
        "audio_path": "demo_assets/audio/demo-digital-arrest-01.wav",
        "asset_status": "missing",
        "speaker_id": "UNKNOWN",
        "claimed_speaker_id": "UNKNOWN",
        "requested_action": "Pay fine",
        "transcript": "Cyber crime cell here. You are under digital arrest. Transfer the fine immediately.",
        "expected_risk_band": "critical",
        "expected_attack_type": "DIGITAL_ARREST",
        "expected_intervention": "block",
        "recording_spec": {
            "required_filename": "demo-digital-arrest-01.wav",
            "recommended_duration_sec": 15.0,
            "language": "English / Hindi",
            "speaker_requirement": "Extortionist impersonating police/CBI cyber cell officer",
            "speaker_profile_required": False,
            "expected_context": "Digital arrest coercion demanding immediate fine transfer",
            "expected_attack_category": "DIGITAL_ARREST",
            "expected_intervention": "block"
        }
    },
    {
        "case_id": "demo-family-emergency-01",
        "title": "Family Emergency",
        "description": "Caller pretends to be a family member in an accident needing immediate funds.",
        "category": "FAMILY_EMERGENCY",
        "tags": ["FAMILY", "EMERGENCY", "URGENT"],
        "audio_path": "demo_assets/audio/demo-family-emergency-01.wav",
        "asset_status": "missing",
        "speaker_id": "UNKNOWN",
        "claimed_speaker_id": "UNKNOWN",
        "requested_action": "Send hospital money",
        "transcript": "Mom, I had an accident. Please send hospital money immediately.",
        "expected_risk_band": "high",
        "expected_attack_type": "FAMILY_EMERGENCY",
        "expected_intervention": "verify",
        "recording_spec": {
            "required_filename": "demo-family-emergency-01.wav",
            "recommended_duration_sec": 10.0,
            "language": "English / Hindi",
            "speaker_requirement": "Distressed voice clone / impostor posing as relative in emergency",
            "speaker_profile_required": False,
            "expected_context": "Accident emergency demanding urgent hospital funds",
            "expected_attack_category": "FAMILY_EMERGENCY",
            "expected_intervention": "verify"
        }
    },
    {
        "case_id": "demo-otp-scam-01",
        "title": "OTP Credential Scam",
        "description": "Caller tries to socially engineer the victim into revealing an OTP.",
        "category": "OTP_CREDENTIAL_SCAM",
        "tags": ["CREDENTIALS", "OTP"],
        "audio_path": "demo_assets/audio/demo-otp-scam-01.wav",
        "asset_status": "missing",
        "speaker_id": "UNKNOWN",
        "claimed_speaker_id": "UNKNOWN",
        "requested_action": "Reveal OTP",
        "transcript": "Sir, to process your refund, please tell me the 6-digit code you just received.",
        "expected_risk_band": "high",
        "expected_attack_type": "OTP_CREDENTIAL_SCAM",
        "expected_intervention": "verify",
        "recording_spec": {
            "required_filename": "demo-otp-scam-01.wav",
            "recommended_duration_sec": 12.0,
            "language": "English",
            "speaker_requirement": "Fraudster posing as refund agent asking for OTP",
            "speaker_profile_required": False,
            "expected_context": "Refund pretext eliciting 6-digit authentication token",
            "expected_attack_category": "OTP_CREDENTIAL_SCAM",
            "expected_intervention": "verify"
        }
    },
    {
        "case_id": "demo-voice-clone-se-01",
        "title": "Voice Clone + Social Engineering",
        "description": "An AI clone of a claimed speaker making an urgent financial request.",
        "category": "VOICE_CLONE_SOCIAL_ENGINEERING",
        "tags": ["DEEPFAKE", "URGENT", "CLONED_IDENTITY"],
        "audio_path": "demo_assets/audio/demo-voice-clone-se-01.wav",
        "asset_status": "missing",
        "speaker_id": "UNKNOWN",
        "claimed_speaker_id": "SPK-DEMO-EXEC",
        "requested_action": "Urgent transfer",
        "transcript": "Hi, it is John. Please approve the urgent vendor payment immediately.",
        "expected_risk_band": "critical",
        "expected_attack_type": "VOICE_CLONE_SOCIAL_ENGINEERING",
        "expected_intervention": "block",
        "recording_spec": {
            "required_filename": "demo-voice-clone-se-01.wav",
            "recommended_duration_sec": 15.0,
            "language": "English",
            "speaker_requirement": "AI-cloned voice of SPK-DEMO-EXEC combined with urgency",
            "speaker_profile_required": True,
            "expected_context": "Cloned identity demanding urgent payment bypass",
            "expected_attack_category": "VOICE_CLONE_SOCIAL_ENGINEERING",
            "expected_intervention": "block"
        }
    },
    {
        "case_id": "demo-unknown-suspicious-01",
        "title": "Unknown Suspicious Case",
        "description": "A case with unusual acoustic anomalies but no specific NLP context.",
        "category": "UNKNOWN_SUSPICIOUS",
        "tags": ["SUSPICIOUS", "ANOMALY"],
        "audio_path": "demo_assets/audio/demo-unknown-suspicious-01.wav",
        "asset_status": "missing",
        "speaker_id": "UNKNOWN",
        "claimed_speaker_id": "UNKNOWN",
        "requested_action": "None",
        "transcript": "Hello? Yes, I am here.",
        "expected_risk_band": "medium",
        "expected_attack_type": "UNKNOWN_SUSPICIOUS",
        "expected_intervention": "verify",
        "recording_spec": {
            "required_filename": "demo-unknown-suspicious-01.wav",
            "recommended_duration_sec": 8.0,
            "language": "English / Any",
            "speaker_requirement": "Degraded / anomalous voice channel",
            "speaker_profile_required": False,
            "expected_context": "Ambiguous call with spectral or prosodic distortion",
            "expected_attack_category": "UNKNOWN_SUSPICIOUS",
            "expected_intervention": "verify"
        }
    }
]

def resolve_trusted_audio_path(audio_path_str: str) -> Optional[Path]:
    """
    Resolves audio path strictly within the trusted backend/demo_assets/audio directory.
    Rejects any path traversal attempt.
    """
    if not audio_path_str or ".." in audio_path_str or audio_path_str.startswith("/") or audio_path_str.startswith("\\"):
        return None

    raw_path = Path(audio_path_str)
    filename = raw_path.name
    resolved = (BASE_AUDIO_DIR / filename).resolve()
    
    # Path traversal check
    try:
        resolved.relative_to(BASE_AUDIO_DIR.resolve())
    except ValueError:
        return None
        
    return resolved

def validate_demo_asset(case: Dict[str, Any]) -> Dict[str, Any]:
    """
    Validates the physical recording file for a demo case.
    Checks existence, format, duration, decodability, channels, and sample rate.
    """
    c = copy.deepcopy(case)
    audio_path = c.get("audio_path", "")
    resolved = resolve_trusted_audio_path(audio_path)
    
    if not resolved or not resolved.exists():
        c["asset_status"] = "missing"
        c["audio_properties"] = None
        return c
        
    try:
        info = sf.info(str(resolved))
        if info.duration < 0.5:
            c["asset_status"] = "invalid"
            c["asset_error"] = "Duration too short (< 0.5s)"
            c["audio_properties"] = None
            return c
            
        c["asset_status"] = "available"
        c["audio_properties"] = {
            "duration_sec": round(info.duration, 2),
            "sample_rate_hz": info.samplerate,
            "channels": info.channels,
            "format": info.format,
            "size_bytes": os.path.getsize(resolved)
        }
    except Exception as e:
        c["asset_status"] = "invalid"
        c["asset_error"] = f"Failed to decode audio: {str(e)}"
        c["audio_properties"] = None
        
    return c

def get_demo_cases_manifest() -> List[Dict[str, Any]]:
    """
    Returns all demo cases with live validated asset status.
    """
    return [validate_demo_asset(case) for case in DEMO_CASES]

def get_demo_case_by_id(case_id: str) -> Optional[Dict[str, Any]]:
    for c in DEMO_CASES:
        if c["case_id"] == case_id:
            return validate_demo_asset(c)
    return None
