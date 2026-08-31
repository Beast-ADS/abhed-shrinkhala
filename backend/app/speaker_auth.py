import os
import uuid
import time
import numpy as np
import logging
import onnxruntime as ort
from typing import Dict, Optional, Tuple

from pathlib import Path
from app.schemas import (
    SpeakerProfile,
    SpeakerVerificationResult,
    VerificationStatus,
    CanonicalAudio,
)

logger = logging.getLogger(__name__)

DEFAULT_ECAPA_PATH = str(Path(__file__).resolve().parent.parent / "models" / "ecapa-tdnn.onnx")


def cosine_similarity(a: np.ndarray, b: np.ndarray) -> float:
    """Computes cosine similarity between two 1D vectors."""
    a_norm = np.linalg.norm(a)
    b_norm = np.linalg.norm(b)
    if a_norm == 0 or b_norm == 0:
        return 0.0
    return float(np.dot(a, b) / (a_norm * b_norm))


class SpeakerAuthEngine:
    def __init__(self, model_path: Optional[str] = None):
        if model_path is None:
            model_path = DEFAULT_ECAPA_PATH
        self.model_path = model_path
        self.session: Optional[ort.InferenceSession] = None
        self.profiles: Dict[str, SpeakerProfile] = {}
        self.embedding_dimensions = 192

        # Delay loading until needed or explicitly initialized
        if os.path.exists(self.model_path):
            self._load_model()
        else:
            logger.warning(f"Speaker model not found at {self.model_path}. Delaying load.")

    def _load_model(self):
        if self.session is not None:
            return
        
        try:
            logger.info(f"Loading ECAPA-TDNN ONNX model from {self.model_path}")
            # Limit threads for concurrent processing
            sess_options = ort.SessionOptions()
            sess_options.intra_op_num_threads = 2
            self.session = ort.InferenceSession(self.model_path, sess_options)
            logger.info("ECAPA-TDNN ONNX model loaded successfully.")
        except Exception as e:
            logger.error(f"Failed to load speaker model: {e}")
            self.session = None

    def extract_embedding(self, pcm_data: np.ndarray) -> Optional[np.ndarray]:
        """
        Extracts 192-dim speaker embedding using ECAPA-TDNN.
        Expects 1D float32 array at 16kHz.
        """
        if self.session is None:
            self._load_model()
            if self.session is None:
                return None

        try:
            # Expected input shape: [batch, time]
            # Ensure float32 and shape [1, time]
            input_tensor = pcm_data.astype(np.float32)
            if input_tensor.ndim == 1:
                input_tensor = np.expand_dims(input_tensor, axis=0)

            input_name = self.session.get_inputs()[0].name
            
            # Run inference
            t0 = time.time()
            outputs = self.session.run(None, {input_name: input_tensor})
            latency_ms = (time.time() - t0) * 1000
            logger.debug(f"ECAPA-TDNN inference completed in {latency_ms:.2f}ms")

            # Expected output shape: [batch, 1, 192] or [batch, 192]
            embedding = outputs[0]
            if np.isnan(embedding).any():
                logger.error("Model returned NaN embedding.")
                return None

            if embedding.ndim == 3:
                embedding = embedding[0, 0, :]
            elif embedding.ndim == 2:
                embedding = embedding[0, :]
            
            return embedding
        except Exception as e:
            logger.error(f"Error extracting speaker embedding: {e}")
            return None

    async def enroll_speaker(
        self,
        speaker_id: str,
        speaker_name: str,
        canonical_audio: CanonicalAudio,
        consent_confirmed: bool
    ) -> Tuple[bool, str, Optional[SpeakerProfile]]:
        if not consent_confirmed:
            return False, "Biometric consent is required.", None

        # Quality gating
        if not canonical_audio.quality.quality_pass:
            return False, "Audio failed quality check.", None
            
        if not canonical_audio.vad.speech_present:
            return False, "Insufficient speech detected in enrollment audio.", None

        if canonical_audio.duration_ms < 3000:
            return False, "Audio must be at least 3 seconds long.", None

        # Extract embedding
        embedding = self.extract_embedding(canonical_audio.pcm_data)
        if embedding is None:
            return False, "Failed to extract speaker embedding. Model error.", None

        # Create and store profile
        profile = SpeakerProfile(
            profile_id=f"EMB-{uuid.uuid4().hex[:8].upper()}",
            speaker_id=speaker_id,
            speaker_name=speaker_name,
            embedding=embedding,
            embedding_model="ECAPA-TDNN (ONNX)",
            embedding_dimensions=self.embedding_dimensions,
            sample_duration_sec=canonical_audio.duration_ms / 1000.0,
            audio_quality=canonical_audio.quality,
            enrollment_timestamp=time.time(),
            consent_confirmed=consent_confirmed,
            status="active"
        )
        
        self.profiles[speaker_id] = profile
        logger.info(f"Successfully enrolled speaker {speaker_id} ({speaker_name}).")
        
        from .database import get_db
        import datetime
        db = get_db()
        if db is not None:
            try:
                now = datetime.datetime.utcnow().isoformat() + "Z"
                await db.speakers.update_one(
                    {"speaker_id": speaker_id},
                    {"$set": {
                        "speaker_id": speaker_id,
                        "full_name": speaker_name,
                        "enrollment_status": "enrolled",
                        "consent_record": {"consent_given": consent_confirmed, "timestamp": now},
                        "updated_at": now,
                    }, "$setOnInsert": {"created_at": now}},
                    upsert=True
                )
                await db.speaker_profiles.insert_one({
                    "profile_id": profile.profile_id,
                    "speaker_id": speaker_id,
                    "embedding_model": profile.embedding_model,
                    "vector_dimensions": profile.embedding_dimensions,
                    "embedding_vector": profile.embedding.tolist(),
                    "sample_duration_seconds": profile.sample_duration_sec,
                    "sample_snr_db": profile.audio_quality.snr_estimate_db if profile.audio_quality else 0.0,
                    "status": "active",
                    "created_at": now
                })
            except Exception as e:
                logger.error(f"Failed to persist speaker to MongoDB: {e}")
        
        return True, "Speaker successfully enrolled.", profile

    async def verify_speaker(
        self,
        claimed_speaker_id: str,
        canonical_audio: CanonicalAudio,
        threshold: float = 0.65
    ) -> SpeakerVerificationResult:
        """
        Verifies if the audio matches the enrolled profile for claimed_speaker_id.
        """
        t0 = time.time()
        
        # Base failure result
        result = SpeakerVerificationResult(
            claimed_speaker_id=claimed_speaker_id,
            enrolled_profile_available=False,
            verification_status=VerificationStatus.no_profile,
            verification_threshold=threshold,
            inference_latency_ms=0.0
        )

        # 1. Check Profile
        profile = await self.get_profile(claimed_speaker_id)
        if not profile:
            return result
            
        result.enrolled_profile_available = True

        # 2. Check Audio Quality
        # If speech ratio is very low or completely silent, skip inference
        if not canonical_audio.vad.speech_present or canonical_audio.quality.snr_estimate_db < 5.0:
            result.verification_status = VerificationStatus.insufficient_quality
            return result
            
        # 3. Extract Embedding
        current_embedding = self.extract_embedding(canonical_audio.pcm_data)
        if current_embedding is None:
            # Model error or fallback
            result.verification_status = VerificationStatus.insufficient_quality
            return result

        # 4. Calculate Similarity
        sim = cosine_similarity(profile.embedding, current_embedding)
        latency_ms = (time.time() - t0) * 1000
        
        is_match = sim >= threshold
        
        result.cosine_similarity = sim
        result.is_match = is_match
        result.inference_latency_ms = round(latency_ms, 2)
        result.verification_status = VerificationStatus.verified if is_match else VerificationStatus.mismatch
        
        return result

    async def get_profile(self, speaker_id: str) -> Optional[SpeakerProfile]:
        if speaker_id in self.profiles:
            return self.profiles[speaker_id]
        
        from .database import get_db
        db = get_db()
        if db is not None:
            try:
                doc = await db.speaker_profiles.find_one({"speaker_id": speaker_id, "status": "active"})
                if doc:
                    from app.schemas import AudioQualityMetrics
                    profile = SpeakerProfile(
                        profile_id=doc["profile_id"],
                        speaker_id=doc["speaker_id"],
                        speaker_name="",
                        embedding=np.array(doc["embedding_vector"], dtype=np.float32),
                        embedding_model=doc["embedding_model"],
                        embedding_dimensions=doc["vector_dimensions"],
                        sample_duration_sec=doc["sample_duration_seconds"],
                        audio_quality=AudioQualityMetrics(snr_estimate_db=doc.get("sample_snr_db", 0.0), clipping_ratio=0.0, signal_level_rms=0.0, quality_pass=True),
                        enrollment_timestamp=time.time(),
                        consent_confirmed=True,
                        status=doc["status"]
                    )
                    self.profiles[speaker_id] = profile
                    return profile
            except Exception as e:
                logger.error(f"Failed to fetch speaker from MongoDB: {e}")
        return None

    async def revoke_profile(self, speaker_id: str) -> bool:
        success = False
        if speaker_id in self.profiles:
            del self.profiles[speaker_id]
            success = True
            
        from .database import get_db
        db = get_db()
        if db is not None:
            try:
                res = await db.speaker_profiles.update_many(
                    {"speaker_id": speaker_id},
                    {"$set": {"status": "revoked"}}
                )
                if res.modified_count > 0:
                    success = True
            except Exception:
                pass
        return success

# Global instance
speaker_engine = SpeakerAuthEngine()
