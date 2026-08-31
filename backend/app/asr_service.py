import os
import time
import asyncio
from typing import Dict, Any, Optional, Tuple, List
import numpy as np

from faster_whisper import WhisperModel

from .schemas import CanonicalAudio

class ASRService:
    def __init__(self, model_size: str = "base"):
        self.model_size = model_size
        self._model: Optional[WhisperModel] = None
        
        # Session state for streaming
        # session_id -> { "audio_buffer": np.ndarray, "transcript": str, "last_transcribed_len": int, "segments": List[str] }
        self._sessions: Dict[str, Dict[str, Any]] = {}
        
        # Rolling accumulation constants
        self.STREAM_ACCUMULATION_THRESHOLD_SEC = 3.0
        
    def _get_model(self) -> WhisperModel:
        if self._model is None:
            # CPU configuration, float32 to avoid quantization issues on older CPUs if needed,
            # but int8 is typically much faster for CPU. We'll use int8 compute type for CPU.
            self._model = WhisperModel(self.model_size, device="cpu", compute_type="int8", cpu_threads=4)
        return self._model

    def transcribe_audio(self, canonical_audio: CanonicalAudio) -> Dict[str, Any]:
        """Transcribe an entire audio file (upload path)."""
        if canonical_audio.duration_ms < 100:
            return {
                "transcript": "",
                "language": None,
                "status": "INSUFFICIENT_AUDIO",
                "processing_time": 0.0
            }
            
        start_time = time.time()
        try:
            model = self._get_model()
            # canonical_audio.pcm_data is float32 16kHz mono
            audio_data = canonical_audio.pcm_data
            
            segments, info = model.transcribe(audio_data, beam_size=5)
            
            # consume the generator
            text = " ".join([segment.text for segment in segments]).strip()
            
            status = "TRANSCRIBED" if text else "NO_SPEECH"
            
            return {
                "transcript": text,
                "language": info.language,
                "status": status,
                "processing_time": round(time.time() - start_time, 3)
            }
        except Exception as e:
            return {
                "transcript": "",
                "language": None,
                "status": "ASR_ERROR",
                "error": str(e),
                "processing_time": round(time.time() - start_time, 3)
            }

    def transcribe_stream(self, session_id: str, canonical_audio: CanonicalAudio, is_final: bool = False) -> Dict[str, Any]:
        """
        Incrementally transcribe streaming audio chunks.
        Accumulates chunks and transcribes every ~3 seconds or upon speech pause.
        """
        start_time = time.time()
        
        if session_id not in self._sessions:
            self._sessions[session_id] = {
                "audio_buffer": np.array([], dtype=np.float32),
                "transcript": "",
                "segments": [],
                "language": None,
                "last_run_duration": 0.0
            }
            
        session = self._sessions[session_id]
        
        # Append new audio chunk to rolling buffer
        if canonical_audio.pcm_data is not None and len(canonical_audio.pcm_data) > 0:
            session["audio_buffer"] = np.concatenate([session["audio_buffer"], canonical_audio.pcm_data])
            
        buffer_duration_sec = len(session["audio_buffer"]) / 16000.0
        
        # Check if we should run ASR
        # We run it if:
        # 1. We have accumulated enough audio since the last run (e.g., > 3.0 seconds)
        # 2. Or a speech pause is detected (vad is false) and we have some audio
        # 3. Or it's the final chunk
        
        vad_active = False
        if hasattr(canonical_audio, 'vad') and canonical_audio.vad:
            vad_active = canonical_audio.vad.speech_present
            
        should_run_asr = is_final or \
                         (buffer_duration_sec >= self.STREAM_ACCUMULATION_THRESHOLD_SEC) or \
                         (not vad_active and buffer_duration_sec >= 1.0)
                         
        if not should_run_asr:
            return {
                "transcript": session["transcript"],
                "language": session["language"],
                "status": "READY",
                "processing_time": 0.0,
                "is_new": False
            }
            
        # Run ASR on the accumulated buffer
        try:
            model = self._get_model()
            segments, info = model.transcribe(session["audio_buffer"], beam_size=5)
            
            new_text = " ".join([seg.text for seg in segments]).strip()
            
            if info.language:
                session["language"] = info.language
                
            if new_text:
                session["segments"].append(new_text)
                session["transcript"] = " ".join(session["segments"]).strip()
                
            # Reset buffer after transcription
            session["audio_buffer"] = np.array([], dtype=np.float32)
            
            status = "TRANSCRIBED" if session["transcript"] else "NO_SPEECH"
            
            return {
                "transcript": session["transcript"],
                "language": session["language"],
                "status": status,
                "processing_time": round(time.time() - start_time, 3),
                "is_new": bool(new_text)
            }
            
        except Exception as e:
            return {
                "transcript": session["transcript"],
                "language": session["language"],
                "status": "ASR_ERROR",
                "error": str(e),
                "processing_time": round(time.time() - start_time, 3),
                "is_new": False
            }
            
    def end_session(self, session_id: str):
        """Release session memory."""
        if session_id in self._sessions:
            del self._sessions[session_id]

asr_service = ASRService(model_size="base")
