import os
import time
import logging
import numpy as np
from typing import Dict, Optional

try:
    import onnxruntime as ort
except ImportError:
    ort = None

from pathlib import Path
from app.schemas import CanonicalAudio, DeepfakeResult, DetectorStatus

logger = logging.getLogger(__name__)

DEFAULT_AASIST_PATH = str(Path(__file__).resolve().parent.parent / "models" / "aasist-l.onnx")

class AASISTInference:
    def __init__(self, model_path: Optional[str] = None, alpha: float = 0.3):
        if model_path is None:
            model_path = DEFAULT_AASIST_PATH
        self.model_path = model_path
        self.alpha = alpha
        self.session: Optional[ort.InferenceSession] = None
        self.buffers: Dict[str, np.ndarray] = {}
        self.smoothed_scores: Dict[str, float] = {}
        self.target_samples = 64600  # ~4.0375 seconds at 16000 Hz
        
        if ort is None:
            logger.warning("onnxruntime is not installed. AASIST-L inference will fail if invoked.")
            return

        if os.path.exists(self.model_path):
            try:
                self.session = ort.InferenceSession(self.model_path, providers=['CPUExecutionProvider'])
                logger.info(f"Loaded AASIST-L ONNX model from {self.model_path}")
            except Exception as e:
                logger.error(f"Failed to load AASIST-L ONNX model: {e}")
        else:
            logger.warning(f"AASIST-L ONNX model not found at {self.model_path}. Inference will be disabled.")

    def reset_session(self, session_id: str):
        """Clears the buffer and smoothing state for a session."""
        self.buffers.pop(session_id, None)
        self.smoothed_scores.pop(session_id, None)

    def process_window(self, session_id: str, window: CanonicalAudio) -> DeepfakeResult:
        """
        Process a new 1000ms CanonicalAudio window.
        Assumes Windows are overlapping (shift is typically 500ms).
        """
        if self.session is None:
            return DeepfakeResult(detector_status=DetectorStatus.error)

        if not window.vad.speech_present:
            return DeepfakeResult(detector_status=DetectorStatus.skipped_silence)
            
        if not window.quality.quality_pass:
            # We can optionally skip or proceed. The plan said VAD/Quality skipping.
            return DeepfakeResult(detector_status=DetectorStatus.skipped_quality)

        pcm_data = np.array(window.pcm_data, dtype=np.float32)
        
        if session_id not in self.buffers:
            # First window
            self.buffers[session_id] = pcm_data
        else:
            # Append only the last 8000 samples assuming 500ms shift.
            new_samples = pcm_data[-8000:] if len(pcm_data) >= 8000 else pcm_data
            self.buffers[session_id] = np.concatenate([self.buffers[session_id], new_samples])

        # Truncate buffer to target_samples (keep latest)
        if len(self.buffers[session_id]) > self.target_samples:
            self.buffers[session_id] = self.buffers[session_id][-self.target_samples:]

        current_buffer = self.buffers[session_id]
        
        # Warm-up check
        if len(current_buffer) < self.target_samples:
            return DeepfakeResult(detector_status=DetectorStatus.warming_up)

        # Inference
        try:
            start_time = time.time()
            input_tensor = np.expand_dims(current_buffer, axis=0) # Shape: (1, 64600)
            ort_inputs = {self.session.get_inputs()[0].name: input_tensor}
            logits = self.session.run(None, ort_inputs)[0] # Shape: (1, 2)
            
            # Softmax
            exp_logits = np.exp(logits[0] - np.max(logits[0]))
            probs = exp_logits / exp_logits.sum()
            
            genuine_prob = float(probs[0])
            spoof_prob = float(probs[1])
            
            if np.isnan(spoof_prob) or np.isnan(genuine_prob):
                logger.error("Model returned NaN logits.")
                return DeepfakeResult(detector_status=DetectorStatus.error)
            
            # EMA Smoothing
            if session_id not in self.smoothed_scores:
                self.smoothed_scores[session_id] = spoof_prob
            else:
                prev = self.smoothed_scores[session_id]
                self.smoothed_scores[session_id] = self.alpha * spoof_prob + (1 - self.alpha) * prev
                
            smoothed_score = self.smoothed_scores[session_id]
            latency_ms = (time.time() - start_time) * 1000

            return DeepfakeResult(
                detector_status=DetectorStatus.analyzed,
                spoof_score=spoof_prob,
                smoothed_spoof_score=smoothed_score,
                genuine_score=genuine_prob,
                inference_latency_ms=latency_ms
            )
            
        except Exception as e:
            logger.error(f"Inference error: {e}")
            return DeepfakeResult(detector_status=DetectorStatus.error)

# Global Instance
voice_intelligence_engine = AASISTInference()
