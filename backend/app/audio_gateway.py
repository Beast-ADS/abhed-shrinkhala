import io
import time
import numpy as np
import soundfile as sf
import scipy.signal
from typing import Optional, Dict
from .schemas import AudioSessionState, AudioSessionStatus, CanonicalAudio
from .dsp_features import preprocess_audio

class AudioGateway:
    def __init__(self):
        self.sessions: Dict[str, AudioSessionState] = {}
        self.chunk_size_samples = 8000  # 500ms at 16kHz
        self.window_size_samples = 16000  # 1.0s window for MVP (can be up to 48000)

    def create_session(self, session_id: str, source_type: str = "microphone") -> AudioSessionState:
        session = AudioSessionState(
            session_id=session_id,
            status=AudioSessionStatus.initialized,
            source_type=source_type,
            created_at=time.time(),
            buffer=np.array([], dtype=np.float32),
            window_index=0,
            start_time_ms=time.time() * 1000
        )
        self.sessions[session_id] = session
        return session

    def get_session(self, session_id: str) -> Optional[AudioSessionState]:
        return self.sessions.get(session_id)

    def end_session(self, session_id: str):
        if session_id in self.sessions:
            self.sessions[session_id].status = AudioSessionStatus.completed
            # We remove it to free memory, as no raw audio should be retained
            del self.sessions[session_id]

    def process_ws_chunk(self, session_id: str, pcm_bytes: bytes) -> Optional[CanonicalAudio]:
        """
        Receives 16-bit little-endian PCM bytes (500ms chunks ideally),
        appends to rolling buffer, and returns a CanonicalAudio window if enough data is accumulated.
        """
        session = self.get_session(session_id)
        if not session:
            return None

        # Convert int16 to float32
        audio_array = np.frombuffer(pcm_bytes, dtype=np.int16).astype(np.float32) / 32768.0

        # Append to rolling buffer
        session.buffer = np.concatenate((session.buffer, audio_array))

        # Check if we have enough for a window
        if len(session.buffer) >= self.window_size_samples:
            window_data = session.buffer[:self.window_size_samples]
            
            # Slide window by chunk_size_samples (500ms hop)
            session.buffer = session.buffer[self.chunk_size_samples:]
            
            window_start_ms = session.window_index * 500.0
            window = preprocess_audio(
                raw_data=window_data,
                orig_sr=16000,
                source_type=session.source_type,
                session_id=session_id,
                window_index=session.window_index,
                window_start_ms=window_start_ms,
                dtype_str='float32'
            )
            session.window_index += 1
            return window

        return None

    def process_uploaded_file(self, file_bytes: bytes, filename: str) -> CanonicalAudio:
        """
        Decodes a full uploaded file (WAV/MP3/FLAC) and preprocesses it.
        Uses in-memory robust decoding.
        """
        try:
            data, samplerate = sf.read(io.BytesIO(file_bytes), dtype='float32', always_2d=True)
        except Exception as e:
            raise ValueError(f"Failed to decode audio format for {filename}: {str(e)}")

        # DSP Features Pipeline handles mono and resampling
        canonical_audio = preprocess_audio(
            raw_data=data,
            orig_sr=samplerate,
            source_type="upload",
            dtype_str='float32'
        )
        return canonical_audio

audio_gateway = AudioGateway()
