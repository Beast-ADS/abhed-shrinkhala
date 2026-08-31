# pyrefly: ignore [missing-import]
from fastapi import FastAPI, HTTPException, UploadFile, File, Form
# pyrefly: ignore [missing-import]
from fastapi.middleware.cors import CORSMiddleware
# pyrefly: ignore [missing-import]
from fastapi.staticfiles import StaticFiles
from pathlib import Path
from typing import Optional
import uuid
from fastapi import WebSocket, WebSocketDisconnect

from .config import DEFAULT_POLICY, MESSAGES, STATIC_DIR, DATA_DIR, load_policy
from .schemas import ScoreRequest, OverrideRequest, FeedbackRequest, ProceedRequest, CancelRequest, ScoreResponse, Decision, SessionStartRequest, SessionStartResponse, AudioSessionStatus, VoiceImpersonationContext, InterventionRequest, InterventionResponse, InterventionState
from .intervention_engine import InterventionEngine, intervention_engine
from .audio_gateway import audio_gateway
from .voice_intelligence import voice_intelligence_engine
from .speaker_auth import speaker_engine
from .risk_engine import RiskEngine
from .attack_classification import AttackClassifier
from .nlp_urgency import detect_urgency
from .voice_analysis import analyze_voice
from .evidence_store import EvidenceStore
from .bank_alert import BankAlertClient
from .transaction_store import TransactionStore
from .conversation_analysis import analyze_conversation, CallAnalysisStore
import time
import datetime
import asyncio
app = FastAPI(title="Parakh (परख) AI — UPI Fraud Intervention Engine", version="2.0.0")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_methods=["*"],
    allow_headers=["*"],
)

store = TransactionStore(DATA_DIR / "transactions.json")
evidence = EvidenceStore(DATA_DIR / "evidence_chain.json")
call_store = CallAnalysisStore(DATA_DIR / "call_analyses.json")
policy = load_policy(DATA_DIR / "policy.json")
engine = RiskEngine(policy)
intervention_engine = InterventionEngine(policy)
attack_classifier = AttackClassifier()
bank = BankAlertClient(hmac_key=policy.get("alerts", {}).get("hmac_key", "dev-bank-alert-key-change-me"))

# pyrefly: ignore [missing-import]
from fastapi.responses import RedirectResponse

from .database import connect_to_mongo, close_mongo_connection, get_db

app.mount("/static", StaticFiles(directory=STATIC_DIR), name="static")

@app.get("/")
def read_root():
    return RedirectResponse(url="/static/index.html")

@app.on_event("startup")
async def startup_event():
    await connect_to_mongo()

@app.on_event("shutdown")
async def shutdown_event():
    await close_mongo_connection()

# Temporary mapping to store session metadata
_session_metadata = {}


def _build_decision(risk_level: str, risk_score: float, txn: ScoreRequest, explanation: list, warnings: list) -> Decision:
    holds = policy.get("holds", {})
    verification_threshold = policy.get("verification_threshold", 55.0)
    cooling_off_threshold = policy.get("cooling_off_threshold", 85.0)
    hard_block_threshold = policy.get("hard_block_threshold", 95.0)

    if risk_level == "critical":
        if risk_score >= hard_block_threshold:
            action = "block"
            hold_hours = 999.0
            steps = [
                {"step": "block_payment", "description": "Payment blocked for user safety."},
                {"step": "notify_bank", "description": "Bank fraud desk notified via secure alert."},
                {"step": "contact_user", "description": "User contacted via registered channels."},
            ]
        elif risk_score >= cooling_off_threshold:
            action = "cooling_off_wallet"
            hold_hours = holds.get("critical_hours", 24.0)
            steps = [
                {"step": "cooling_off_wallet", "description": f"Funds moved to cooling-off wallet for {hold_hours:.0f} hours."},
                {"step": "notify_bank", "description": "Bank fraud desk notified via secure alert."},
                {"step": "trusted_contact_review", "description": "Trusted contact verification offered."},
            ]
        else:
            action = "hold"
            hold_hours = holds.get("critical_hours", 24.0)
            steps = [
                {"step": "hold_payment", "description": f"Payment held for {hold_hours:.0f} hours."},
                {"step": "independent_verification", "description": "OTP + trusted contact verification required."},
                {"step": "notify_bank", "description": "Bank fraud desk notified via secure alert."},
            ]
    elif risk_level == "high":
        action = "verify"
        hold_hours = holds.get("high_hours", 2.0)
        steps = [
            {"step": "hold_payment", "description": f"Payment held for {hold_hours:.0f} hours pending verification."},
            {"step": "independent_verification", "description": "OTP verification required before release."},
        ]
    else:
        action = "allow"
        hold_hours = 0.0
        if risk_score >= verification_threshold * 0.85:
            steps = [{"step": "display_warning", "description": "Warning banner displayed."}]
        else:
            steps = [{"step": "display_notice", "description": "Payment processed normally."}]

    urgent_text = txn.urgency_text or ""
    if urgent_text:
        u = detect_urgency(urgent_text)
        if u["urgency_score"] > 0.35 and action == "allow":
            action = "coach"
            steps.insert(0, {"step": "coaching_banner", "description": "Real-time coaching banner shown: verify you are not being pressured."})

    lang = "hi" if any("\u0900" <= ch <= "\u097F" for ch in (txn.urgency_text or "")) else "en"
    messages = MESSAGES.get(lang, MESSAGES["en"])
    if action == "block":
        msg_key = "block"
    elif action == "cooling_off_wallet":
        msg_key = "cooling"
    elif action == "verify":
        msg_key = "verify" if risk_level == "high" else "high"
    elif action == "coach":
        msg_key = "coach"
    elif risk_level == "medium":
        msg_key = "medium"
    else:
        msg_key = "low"

    return Decision(
        action=action,
        risk_level=risk_level,
        risk_score=round(risk_score, 2),
        hold_hours=hold_hours,
        steps=steps,
        messages=messages,
        verified=False,
    )


@app.get("/")
def root():
    return {"service": "Parakh (परख) AI — UPI Fraud Intervention Engine", "docs": "/docs", "simulator": "/static/index.html", "dashboard": "/static/dashboard.html"}


@app.post("/api/session/start", response_model=SessionStartResponse)
async def session_start(req: SessionStartRequest):
    session_id = f"ses-{int(time.time())}-{uuid.uuid4().hex[:8]}"
    audio_gateway.create_session(session_id, source_type="microphone")
    
    _session_metadata[session_id] = {
        "claimed_speaker_id": req.claimed_speaker_id,
        "peak_risk_score": 0.0,
        "peak_risk_level": "low",
        "primary_attack_type": "GENUINE_CALL",
        "intervention_state": "normal"
    }
    
    is_enrolled = bool(await speaker_engine.get_profile(req.claimed_speaker_id))
    
    db = get_db()
    if db is not None:
        try:
            await db.sessions.insert_one({
                "session_id": session_id,
                "claimed_speaker_id": req.claimed_speaker_id,
                "channel": "telecom_voip",
                "status": "initialized",
                "started_at": datetime.datetime.utcnow().isoformat() + "Z",
                "max_risk_score": 0.0,
                "peak_risk_level": "low",
                "total_windows_analyzed": 0,
                "total_duration_sec": 0.0
            })
        except Exception:
            pass
    
    return SessionStartResponse(
        session_id=session_id,
        status=AudioSessionStatus.initialized,
        ws_stream_url=f"/ws/audio/stream/{session_id}",
        claimed_speaker_enrolled=is_enrolled,
        created_at=str(time.time()),
        audio_spec={"sample_rate_hz": 16000, "channels": 1, "format": "pcm_s16le"}
    )


@app.websocket("/ws/audio/stream/{session_id}")
async def audio_stream(websocket: WebSocket, session_id: str):
    await websocket.accept()
    session = audio_gateway.get_session(session_id)
    if not session:
        await websocket.close(code=1008)
        return

    session.status = AudioSessionStatus.active
    try:
        while True:
            data = await websocket.receive_bytes()
            window = audio_gateway.process_ws_chunk(session_id, data)
            if window:
                deepfake_res = voice_intelligence_engine.process_window(session_id, window)
                if deepfake_res.detector_status.value == "skipped_silence":
                    last_df = _session_metadata.get(session_id, {}).get("last_deepfake")
                    if last_df and last_df.detector_status.value == "analyzed":
                        deepfake_res = last_df
                
                claimed_speaker_id = _session_metadata.get(session_id, {}).get("claimed_speaker_id", "UNKNOWN")
                speaker_res = await speaker_engine.verify_speaker(claimed_speaker_id, window)
                if speaker_res.verification_status.value in ["insufficient_quality", "skipped_silence"]:
                    last_spk = _session_metadata.get(session_id, {}).get("last_speaker")
                    if last_spk and last_spk.verification_status.value not in ["insufficient_quality", "skipped_silence", "error"]:
                        speaker_res = last_spk
                
                from .asr_service import asr_service
                asr_result = asr_service.transcribe_stream(session_id, window, is_final=False)
                session_transcript = asr_result.get("transcript", "")
                
                # Optional: run conversational analysis dynamically if transcript grows
                analysis = None
                if session_transcript:
                    turns = session_transcript.splitlines() if "\n" in session_transcript else [session_transcript]
                    # We might not want to run LLM analysis every 500ms chunk, but in this MVP 
                    # we will just extract basic cues if the transcript is non-empty.
                    # The existing classification pipeline is quite lightweight.
                    analysis = conversation_analyze({"turns": turns, "source": "microphone", "txn_id": None, "engine": "auto"})

                voice_ctx = VoiceImpersonationContext(
                    session_id=session_id,
                    deepfake_result=deepfake_res,
                    speaker_result=speaker_res,
                    prosody_features=window.prosody,
                    spectral_features=window.spectral,
                    text_context=session_transcript
                )
                risk_res = engine.score_voice_impersonation(voice_ctx)
                
                # Classify Attack
                attack_res = attack_classifier.classify(voice_ctx, risk_res, analysis)
                risk_res.attack_classification = attack_res
                
                if session_id in _session_metadata:
                    _session_metadata[session_id]["last_risk_result"] = risk_res
                    _session_metadata[session_id]["last_deepfake"] = deepfake_res
                    _session_metadata[session_id]["last_speaker"] = speaker_res
                    _session_metadata[session_id]["last_window"] = window
                    curr_peak = _session_metadata[session_id].get("peak_risk_score", 0.0)
                    if risk_res.score >= curr_peak:
                        _session_metadata[session_id]["peak_risk_score"] = risk_res.score
                        _session_metadata[session_id]["peak_risk_level"] = risk_res.level
                    if attack_res:
                        _session_metadata[session_id]["primary_attack_type"] = attack_res.primary_attack_type.value
                
                db = get_db()
                if db is not None:
                    try:
                        now = datetime.datetime.utcnow().isoformat() + "Z"
                        await db.voice_analysis.insert_one({
                            "session_id": session_id,
                            "window_index": window.window_index,
                            "window_start_ms": int(window.window_index * 500),
                            "window_end_ms": int((window.window_index * 500) + window.duration_ms),
                            "vad_active": window.vad.is_speech if window.vad else False,
                            "deepfake": deepfake_res.model_dump() if deepfake_res else None,
                            "speaker_verification": speaker_res.model_dump() if speaker_res else None,
                            "prosody": window.prosody.model_dump() if window.prosody else None,
                            "spectral": window.spectral.model_dump() if window.spectral else None,
                            "created_at": now
                        })
                        
                        await db.risk_events.insert_one({
                            "event_id": f"RSK-{uuid.uuid4().hex[:8]}",
                            "session_id": session_id,
                            "timestamp": now,
                            "risk_score": risk_res.score,
                            "risk_level": risk_res.level,
                            "threat_state": attack_res.primary_attack_type.value if attack_res else None,
                            "decision_action": risk_res.action,
                            "feature_contributions": [c.as_dict() for c in risk_res.contributions],
                            "explanations": risk_res.explanation
                        })
                        
                        await db.sessions.update_one(
                            {"session_id": session_id},
                            {
                                "$set": {"status": "active", "ended_at": None},
                                "$max": {"max_risk_score": risk_res.score},
                                "$inc": {"total_windows_analyzed": 1, "total_duration_sec": window.duration_ms / 1000.0}
                            }
                        )
                    except Exception:
                        pass
                
                # Send back telemetry frame containing all separate intelligence signals and real-time risk
                await websocket.send_json({
                    "type": "telemetry",
                    "window_index": window.window_index,
                    "duration_ms": window.duration_ms,
                    "status": "processed",
                    "instant_risk_score": risk_res.score,
                    "instant_risk_level": risk_res.level,
                    "action": risk_res.action,
                    "deepfake": deepfake_res.model_dump() if deepfake_res else None,
                    "speaker": speaker_res.model_dump() if speaker_res else None,
                    "prosody": window.prosody.model_dump() if window.prosody else None,
                    "spectral": window.spectral.model_dump() if window.spectral else None,
                    "quality": window.quality.model_dump() if window.quality else None,
                    "vad": window.vad.model_dump() if window.vad else None,
                    "attack_classification": attack_res.model_dump() if attack_res else None,
                    "contributions": [c.as_dict() for c in risk_res.contributions],
                    "explanations": risk_res.explanation,
                    "warnings": risk_res.warnings,
                    "transcript": asr_result.get("transcript"),
                    "transcript_status": asr_result.get("status", "READY"),
                    "detected_language": asr_result.get("language")
                })
    except WebSocketDisconnect:
        audio_gateway.end_session(session_id)
        voice_intelligence_engine.reset_session(session_id)
        from .asr_service import asr_service
        asr_service.end_session(session_id)
        if session_id in _session_metadata:
            _session_metadata[session_id]["status"] = "completed"


@app.get("/api/session/{session_id}/risk")
def get_session_risk(session_id: str):
    session = audio_gateway.get_session(session_id)
    meta = _session_metadata.get(session_id)
    if not session and not meta:
        raise HTTPException(404, f"Session {session_id} not found")
        
    last_risk = meta.get("last_risk_result") if meta else None
    if not last_risk:
        return {
            "session_id": session_id,
            "timestamp": str(time.time()),
            "status": session.status.value if session else "active",
            "risk_score": 0.0,
            "risk_level": "low",
            "threat_classification": "NONE",
            "action_recommended": "monitor",
            "metrics": {
                "deepfake_probability": 0.0,
                "speaker_match_score": 0.0,
                "speaker_verified": False,
                "prosody_anomaly_score": 0.0,
            },
            "feature_breakdown": [],
            "active_warnings": [],
            "explanations": ["Session initialized, awaiting audio frames."]
        }
        
    threat_class = last_risk.explanation[0] if last_risk.explanation else "NORMAL"
    if hasattr(last_risk, "attack_classification") and last_risk.attack_classification:
        threat_class = last_risk.attack_classification.primary_attack_type.value

    return {
        "session_id": session_id,
        "timestamp": str(time.time()),
        "status": session.status.value if session else "active",
        "risk_score": last_risk.score,
        "risk_level": last_risk.level,
        "threat_classification": threat_class,
        "attack_classification": last_risk.attack_classification.model_dump() if last_risk.attack_classification else None,
        "action_recommended": last_risk.action,
        "feature_breakdown": [c.as_dict() for c in last_risk.contributions],
        "active_warnings": last_risk.warnings,
        "explanations": last_risk.explanation,
        "signal_status": last_risk.signal_status
    }


@app.post("/api/score", response_model=ScoreResponse)
async def score_transaction(txn: ScoreRequest):
    result = engine.score(
        txn.transaction,
        txn.user,
        txn.call,
        txn.device,
        txn.voice,
        urgency_text=txn.urgency_text,
    )
    decision = _build_decision(result.level, result.score, txn, result.explanation, result.warnings)
    llm_opinion = None

    if txn.use_llm:
        from .llm_analysis import analyze_with_llm, llm_available, llm_settings
        if llm_available():
            turns = txn.transcript_turns
            if not turns and txn.urgency_text:
                turns = [{"speaker": "caller", "text": txn.urgency_text}]
            context = {
                "transaction": txn.transaction.model_dump(),
                "user": txn.user.model_dump(),
                "call": txn.call.model_dump(),
                "device": txn.device.model_dump(),
                "voice": txn.voice.model_dump(),
            }
            llm_opinion = analyze_with_llm(turns or [], context=context, settings=llm_settings())
            if llm_opinion and llm_opinion["verdict"] == "FRAUD" and decision.action == "allow":
                decision = _build_decision("high", max(75.0, result.score), txn, result.explanation, result.warnings)
                decision.action = "verify"
                decision.steps.insert(0, {
                    "step": "ai_agent_escalation",
                    "description": f"AI agent ({llm_opinion.get('llm_model')}) classified the conversation as FRAUD — verification enforced.",
                })
                result.warnings.append("AI agent (LLM) flagged the conversation as fraud — verification enforced")
            elif llm_opinion and llm_opinion["verdict"] == "LEGITIMATE" and decision.action in ("block", "cooling_off_wallet", "hold"):
                result.warnings.append("Note: AI agent (LLM) considers the conversation legitimate — conservative hold kept")

    txn_id = store.create(txn, {"score": result.score, "level": result.level, "decision": decision.model_dump(), "llm_opinion": llm_opinion})

    evidence_id = None
    bank_alert_id = None
    intervention_required = decision.action in ("hold", "verify", "block", "cooling_off_wallet")

    if intervention_required:
        ev = await evidence.append(
            "intervention",
            {
                "risk_score": result.score,
                "risk_level": result.level,
                "action": decision.action,
                "llm_opinion": llm_opinion,
                "features": [c.as_dict() for c in result.contributions],
            },
            parent_txn_id=txn_id,
        )
        evidence_id = ev["entry_id"]

    min_alert_level = policy.get("alerts", {}).get("min_level", "high")
    alert_levels = {"low": 0, "medium": 1, "high": 2, "critical": 3}
    if alert_levels.get(result.level, 0) >= alert_levels.get(min_alert_level, 2):
        alert = await bank.send_alert(txn_id=txn_id, risk_level=result.level, risk_score=result.score, summary=" | ".join(result.explanation[:3]))
        bank_alert_id = alert["payload"]["alert_id"]

    return ScoreResponse(
        txn_id=txn_id,
        risk_score=result.score,
        risk_level=result.level,
        decision=decision,
        feature_breakdown=[c.as_dict() for c in result.contributions],
        explanation=result.explanation,
        warnings=result.warnings,
        hold_hours=decision.hold_hours,
        intervention_required=intervention_required,
        evidence_id=evidence_id,
        bank_alert_id=bank_alert_id,
        llm_opinion=llm_opinion,
    )


@app.post("/api/proceed")
async def proceed(req: ProceedRequest):
    txn = store.get(req.txn_id)
    if not txn:
        raise HTTPException(404, "Transaction not found")
    method = req.verification_method or "none"
    decision = txn["decision"]
    if decision["action"] in ("block",):
        store.update_decision(txn["txn_id"], decision, "blocked")
        return {"status": "blocked", "message": "Payment remains blocked. Contact your bank."}
    if method == "cooling_off_accept":
        decision["verified"] = True
        decision["action"] = "allow"
        store.update_decision(txn["txn_id"], decision, "processed")
        await evidence.append("proceed", {"method": method, "outcome": "released_from_cooling_off"}, parent_txn_id=txn["txn_id"])
        return {"status": "released", "message": "Payment released from cooling-off wallet."}
    if method in ("otp", "trusted_contact", "none"):
        decision["verified"] = True
        decision["action"] = "allow"
        store.update_decision(txn["txn_id"], decision, "processed")
        await evidence.append("proceed", {"method": method, "outcome": "released_after_verification"}, parent_txn_id=txn["txn_id"])
        return {"status": "released", "message": f"Payment released after verification ({method})."}
    raise HTTPException(400, "Unknown verification method")


@app.post("/api/cancel")
async def cancel(req: CancelRequest):
    txn = store.get(req.txn_id)
    if not txn:
        raise HTTPException(404, "Transaction not found")
    decision = txn["decision"]
    decision["action"] = "cancelled"
    store.update_decision(txn["txn_id"], decision, "cancelled")
    await evidence.append("cancel", {"reason": "user_cancelled"}, parent_txn_id=txn["txn_id"])
    return {"status": "cancelled", "message": "Payment cancelled. No funds were moved."}


@app.post("/api/override")
async def override(req: OverrideRequest):
    txn = store.get(req.txn_id)
    if not txn:
        raise HTTPException(404, "Transaction not found")
    override_info = {
        "override_to": req.override_to,
        "reason": req.reason,
        "verified_via_otp": req.verified_via_otp,
        "verified_via_trusted_contact": req.verified_via_trusted_contact,
        "operator_id": req.operator_id,
    }
    store.set_override(txn["txn_id"], override_info)
    await evidence.append("override", override_info, parent_txn_id=txn["txn_id"])
    return {"status": "overridden", "txn_id": txn["txn_id"], **override_info}


@app.post("/api/feedback")
async def feedback(req: FeedbackRequest):
    txn = store.get(req.txn_id)
    if not txn:
        raise HTTPException(404, "Transaction not found")
    fb = {"rating": req.rating, "label": req.label, "comment": req.comment}
    store.set_feedback(txn["txn_id"], fb)
    await evidence.append("feedback", fb, parent_txn_id=txn["txn_id"])
    return {"status": "recorded", "txn_id": txn["txn_id"], **fb}


@app.get("/api/evidence/latest")
def evidence_latest(n: int = 5):
    n = max(1, min(50, n))
    entries = evidence.chain[-n:]
    return {"entries": list(reversed(entries)), "total": len(evidence.chain)}


@app.get("/api/evidence/{txn_id}")
def get_evidence(txn_id: str):
    entries = evidence.find_txn(txn_id)
    if not entries:
        raise HTTPException(404, "No evidence for this transaction")
    return {"txn_id": txn_id, "entries": entries, "chain_status": evidence.verify_chain()}


@app.get("/api/evidence/chain/verify")
def verify_chain():
    return evidence.verify_chain()


@app.get("/api/alerts")
def alerts():
    records = bank.log()
    for record in records:
        record["signature_valid"] = bank.verify_signature(record)
    return {"alerts": records}


@app.get("/api/transactions")
def transactions():
    return {"transactions": store.all()}


@app.get("/api/stats")
def stats():
    return store.stats()


@app.get("/api/urgency")
def urgency(text: str = ""):
    return detect_urgency(text)


@app.get("/api/voice/analyze")
def voice_analyze(prob: Optional[float] = None, conf: Optional[float] = None, dur: Optional[float] = None):
    return analyze_voice(prob, conf, dur)


@app.post("/api/conversation/analyze")
def conversation_analyze(payload: dict):
    """NLP/LLM analysis of a call transcript → intent, pressure, red flags, final opinion.

    engine: "auto" (LLM when configured, else NLP) | "nlp" | "llm"
    context: optional full-situation context (transaction/call/device/voice) for the LLM.
    """
    turns = payload.get("turns")
    if turns is None:
        raise HTTPException(400, "Provide 'turns' (list of {speaker, text} / strings / raw text)")
    engine_mode = payload.get("engine", "auto")
    if engine_mode not in ("auto", "nlp", "llm"):
        raise HTTPException(400, "engine must be 'auto', 'nlp' or 'llm'")

    from .llm_analysis import analyze_with_llm, llm_available, merge_into_analysis
    use_llm = engine_mode == "llm" or (engine_mode == "auto" and llm_available())

    analysis = analyze_conversation(turns, source=payload.get("source", "api"), txn_id=payload.get("txn_id"))
    if analysis.get("analysis_id") is None:
        raise HTTPException(400, analysis.get("error", "Empty conversation"))
    analysis["engine"] = "nlp"

    if use_llm:
        llm = analyze_with_llm(turns, context=payload.get("context"))
        if llm:
            analysis = merge_into_analysis(analysis, llm)
        else:
            analysis["llm_note"] = "LLM engine requested but unavailable (set PARAKH_LLM_API_KEY) — fell back to NLP rules."

    if payload.get("persist", True):
        call_store.append_analysis(analysis)
    return analysis


@app.get("/api/conversation/recent")
def conversation_recent(n: int = 10):
    return {"analyses": call_store.recent(max(1, min(50, n)), kind="analysis"), "total": len(call_store._data)}


@app.post("/api/call/upload")
async def call_upload(
    file: UploadFile = File(...),
    transcript: Optional[str] = Form(None),
    txn_id: Optional[str] = Form(None),
    engine_mode: str = Form("auto", alias="engine"),
    claimed_speaker_id: Optional[str] = Form(None),
):
    """Upload a call recording (wav/mp3/webm/ogg). Optionally attach a transcript —
    analysis runs on the transcript (live transcription via browser Web Speech API
    is offered on the simulator)."""
    if not file.filename:
        raise HTTPException(400, "No file provided")
    safe_name = Path(file.filename).name.replace("\\", "_").replace("/", "_")
    ext = Path(safe_name).suffix.lower() or ".audio"
    if ext not in {".wav", ".mp3", ".webm", ".ogg", ".m4a", ".aac", ".flac", ".amr"}:
        raise HTTPException(400, f"Unsupported audio format: {ext}")
    data = await file.read()
    if len(data) > 25 * 1024 * 1024:
        raise HTTPException(413, "Recording exceeds 25 MB limit")
    if len(data) == 0:
        raise HTTPException(400, "Uploaded file is empty.")
        
    try:
        canonical_audio = audio_gateway.process_uploaded_file(data, safe_name)
        duration_sec = canonical_audio.duration_ms / 1000.0
        # In upload, we process it as a single chunk just to get a score
        # For a full file, we just pass the session_id as the safe_name
        deepfake_res = voice_intelligence_engine.process_window(safe_name, canonical_audio)
        voice_intelligence_engine.reset_session(safe_name)
        
        claimed_id = claimed_speaker_id or "UNKNOWN"
        speaker_res = await speaker_engine.verify_speaker(claimed_id, canonical_audio)
    except ValueError as e:
        raise HTTPException(400, str(e))

    from .asr_service import asr_service
    
    # Run automatic ASR
    asr_result = asr_service.transcribe_audio(canonical_audio)
    generated_transcript = asr_result.get("transcript", "")
    
    # Diagnostic manual transcript precedence
    final_transcript = transcript.strip() if transcript and transcript.strip() else generated_transcript

    analysis = None
    if final_transcript:
        turns = final_transcript.splitlines() if "\n" in final_transcript else [final_transcript]
        analysis = conversation_analyze({"turns": turns, "source": "upload", "txn_id": txn_id, "engine": engine_mode})

    voice_ctx = VoiceImpersonationContext(
        session_id=safe_name,
        deepfake_result=deepfake_res,
        speaker_result=speaker_res,
        prosody_features=canonical_audio.prosody,
        spectral_features=canonical_audio.spectral,
        text_context=final_transcript
    )
    risk_res = engine.score_voice_impersonation(voice_ctx)
    
    # Attack Classification
    attack_res = attack_classifier.classify(voice_ctx, risk_res, analysis)
    risk_res.attack_classification = attack_res

    meta = {
        "filename": safe_name,
        "size_bytes": len(data),
        "format": ext,
        "duration_sec": round(duration_sec, 2),
        "transcript_provided": bool(transcript and transcript.strip()),
        "transcript": asr_result.get("transcript", ""),
        "transcript_status": asr_result.get("status", "READY"),
        "detected_language": asr_result.get("language"),
        "analysis_id": analysis.get("analysis_id") if analysis else None,
        "deepfake": deepfake_res.model_dump() if deepfake_res else None,
        "speaker": speaker_res.model_dump() if speaker_res else None,
        "prosody": canonical_audio.prosody.model_dump() if canonical_audio.prosody else None,
        "spectral": canonical_audio.spectral.model_dump() if canonical_audio.spectral else None,
        "risk": risk_res.as_dict(),
        "attack_classification": attack_res.model_dump() if attack_res else None,
        "contributions": [c.as_dict() for c in risk_res.contributions],

    }
    _session_metadata[safe_name] = {
        "claimed_speaker_id": claimed_id,
        "peak_risk_score": risk_res.score,
        "peak_risk_level": risk_res.level,
        "primary_attack_type": attack_res.primary_attack_type.value if attack_res else "GENUINE_CALL",
        "intervention_state": "normal"
    }
    if txn_id:
        _session_metadata[txn_id] = _session_metadata[safe_name]
    rec_id = call_store.append_recording(meta)
    return {"recording_id": rec_id, **meta, "analysis": analysis}


@app.post("/api/voice/enroll")
async def enroll_speaker(
    speaker_id: str = Form(...),
    speaker_name: str = Form(...),
    consent_confirmed: bool = Form(...),
    audio_file: UploadFile = File(...)
):
    if not audio_file.filename:
        raise HTTPException(400, "No audio file provided.")
        
    data = await audio_file.read()
    if len(data) > 25 * 1024 * 1024:
        raise HTTPException(413, "Audio file too large.")
    if len(data) == 0:
        raise HTTPException(400, "Uploaded audio file is empty.")
        
    try:
        canonical_audio = audio_gateway.process_uploaded_file(data, audio_file.filename)
    except ValueError as e:
        raise HTTPException(400, f"Error processing audio: {e}")
        
    success, msg, profile = await speaker_engine.enroll_speaker(
        speaker_id, speaker_name, canonical_audio, consent_confirmed
    )
    
    if not success:
        raise HTTPException(400, msg)
        
    return {
        "status": "enrolled",
        "speaker_id": profile.speaker_id,
        "speaker_name": profile.speaker_name,
        "profile_id": profile.profile_id,
        "duration_seconds": profile.sample_duration_sec,
        "snr_db": profile.audio_quality.snr_estimate_db,
        "created_at": str(profile.enrollment_timestamp),
        "privacy_notice": "Biometric embedding extracted and securely stored. Raw audio file permanently discarded from memory and disk."
    }

@app.delete("/api/voice/enroll/{speaker_id}")
async def revoke_speaker(speaker_id: str):
    success = await speaker_engine.revoke_profile(speaker_id)
    if not success:
        raise HTTPException(404, "Speaker profile not found.")
    return {
        "status": "revoked",
        "speaker_id": speaker_id,
        "deleted_at": str(time.time()),
        "message": "Speaker biometric voiceprint profile permanently deleted."
    }


@app.get("/api/call/recordings")
def call_recordings(n: int = 20):
    return {"recordings": call_store.recent(max(1, min(50, n)), kind="recording")}


@app.get("/api/llm/status")
def llm_status():
    from .llm_analysis import llm_available, llm_settings
    s = llm_settings()
    return {
        "configured": llm_available(),
        "model": s["model"] if llm_available() else None,
        "base_url": s["base_url"] if llm_available() else None,
        "note": "Set PARAKH_LLM_API_KEY / PARAKH_LLM_MODEL / PARAKH_LLM_BASE_URL to enable the AI-agent engine." if not llm_available() else None,
    }


@app.get("/api/health")
def health():
    return {"status": "ok", "chain_verified": evidence.verify_chain()["verified"]}


@app.get("/api/policy")
def get_policy():
    return policy


@app.post("/api/intervention/action")
async def intervention_action(req: InterventionRequest) -> InterventionResponse:
    # Get session details
    session_data = _session_metadata.get(req.session_id, {})
    if not session_data:
        raise HTTPException(404, "Session not found")
        
    risk_score = session_data.get("peak_risk_score", 0.0)
    risk_level = session_data.get("peak_risk_level", "low")
    attack_type = session_data.get("primary_attack_type", "GENUINE_CALL")
    current_state = session_data.get("intervention_state", "normal")
    
    # Evaluate intervention response
    res = intervention_engine.evaluate_action(
        risk_score=risk_score,
        risk_level=risk_level,
        attack_type=attack_type,
        request=req,
        current_state=current_state
    )
    
    # Update local state
    session_data["intervention_state"] = res.intervention_state.value
    _session_metadata[req.session_id] = session_data
    
    # Persist session intervention state
    from .database import db_state, get_db
    if not db_state.is_degraded:
        db = get_db()
        await db.sessions.update_one(
            {"session_id": req.session_id},
            {"$set": {"intervention_state": res.intervention_state.value}}
        )
        
    # Append to audit evidence chain with specific event types
    audit_map = {
        InterventionState.normal: "NORMAL_ALLOWED",
        InterventionState.warning: "WARNING_ISSUED",
        InterventionState.step_up_pending: "SECONDARY_VERIFICATION_REQUIRED",
        InterventionState.verified: "VERIFICATION_PASSED",
        InterventionState.blocked: "SENSITIVE_ACTION_BLOCKED",
        InterventionState.escalated: "ESCALATION_TRIGGERED",
        InterventionState.cancelled: "USER_CANCELLED_ACTION",
    }
    event_type = audit_map.get(res.intervention_state, "INTERVENTION_EVALUATED")
    if req.user_action == "fail_verification":
        event_type = "VERIFICATION_FAILED"

    await evidence.append(event_type, {
        "session_id": req.session_id,
        "requested_action": req.requested_action.value,
        "intervention_state": res.intervention_state.value,
        "recommended_action": res.recommended_action,
        "risk_score": res.risk_score,
        "risk_level": res.risk_level,
        "reason": res.reason
    }, parent_txn_id=req.session_id)
    
    # Alerting for critical blocked/escalated actions
    if res.intervention_state in (InterventionState.blocked, InterventionState.escalated):
        await bank.send_alert(req.session_id, "critical", risk_score, f"Sensitive Action {res.intervention_state.value.upper()}: {req.requested_action.value}")
        
    return res


@app.post("/api/policy")
def update_policy(new_policy: dict):
    global engine, policy, intervention_engine
    for key in new_policy:
        if key not in {"thresholds", "voice_thresholds", "voice_weights", "holds", "verification_threshold", "cooling_off_threshold", "hard_block_threshold", "voice_risk_weight_cap", "urgent_critical_bonus", "pattern_bonus", "signature_bonus", "voice_pressure_bonus", "social_engineering_bonus", "alerts", "interventions", "critical_action"}:
            raise HTTPException(400, f"Unknown policy key: {key}")
    policy.update(new_policy)
    from .config import save_policy
    save_policy(policy, DATA_DIR / "policy.json")
    engine = RiskEngine(policy)
    intervention_engine.policy = policy
    return {"status": "updated", "policy": policy}

# --- DEMO LIBRARY API ---
from .demo_manifest import get_demo_cases_manifest, get_demo_case_by_id, resolve_trusted_audio_path
import io
from fastapi import File, UploadFile

@app.get("/api/demo/cases")
async def get_demo_cases():
    return get_demo_cases_manifest()

@app.get("/api/demo/cases/{case_id}")
async def get_demo_case(case_id: str):
    case = get_demo_case_by_id(case_id)
    if not case:
        raise HTTPException(404, f"Demo case {case_id} not found")
    return case

@app.post("/api/demo/cases/{case_id}/analyze")
async def analyze_demo_case(case_id: str):
    case = get_demo_case_by_id(case_id)
    if not case:
        raise HTTPException(404, f"Demo case {case_id} not found")
        
    if case.get("asset_status") == "missing":
        raise HTTPException(400, "Demo audio asset is missing")
    if case.get("asset_status") == "invalid":
        raise HTTPException(400, f"Demo audio asset is invalid: {case.get('asset_error', 'Decode failure')}")
        
    resolved_path = resolve_trusted_audio_path(case["audio_path"])
    if not resolved_path or not resolved_path.exists():
        raise HTTPException(400, "Demo audio asset file not found or path invalid")
        
    # If case requires enrolled executive profile and not yet enrolled, auto-enroll profile
    if case.get("claimed_speaker_id") == "SPK-DEMO-EXEC" and not (await speaker_engine.get_profile("SPK-DEMO-EXEC")):
        genuine_exec_path = resolve_trusted_audio_path("demo_assets/audio/demo-genuine-01.wav")
        if genuine_exec_path and genuine_exec_path.exists():
            with open(genuine_exec_path, "rb") as gf:
                g_data = gf.read()
            g_canonical = audio_gateway.process_uploaded_file(g_data, "demo-genuine-01.wav")
            await speaker_engine.enroll_speaker("SPK-DEMO-EXEC", "John Executive", g_canonical, True)

    with open(resolved_path, "rb") as f:
        data = f.read()
        
    dummy_file = UploadFile(filename=resolved_path.name, file=io.BytesIO(data))
    
    return await call_upload(
        file=dummy_file,
        transcript=case.get("transcript"),
        txn_id=None,
        engine_mode="auto",
        claimed_speaker_id=case.get("claimed_speaker_id")
    )

@app.post("/api/demo/reset")
def reset_demo_state():
    """Controlled demo state reset: clears transient session memory without deleting models or persistent logs."""
    global _session_metadata
    _session_metadata.clear()
    audio_gateway.sessions.clear()
    voice_intelligence_engine.buffers.clear()
    voice_intelligence_engine.smoothed_scores.clear()
    engine.session_history.clear()
    return {
        "status": "reset",
        "timestamp": str(time.time()),
        "message": "Demo transient session and risk state reset successfully."
    }