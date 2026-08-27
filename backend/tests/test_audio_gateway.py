import pytest
import numpy as np
from app.audio_gateway import AudioGateway

def test_audio_gateway_process_ws_chunk():
    gateway = AudioGateway()
    gateway.create_session("test_sess", "microphone")
    
    # 500ms of 16kHz audio = 8000 samples. 16-bit PCM = 16000 bytes.
    # We simulate a perfect chunk.
    chunk_bytes = np.zeros(8000, dtype=np.int16).tobytes()
    
    # First chunk (500ms) - should return None since window is 1000ms
    window1 = gateway.process_ws_chunk("test_sess", chunk_bytes)
    assert window1 is None
    
    # Second chunk (500ms) - should complete the 1000ms window
    window2 = gateway.process_ws_chunk("test_sess", chunk_bytes)
    assert window2 is not None
    assert window2.session_id == "test_sess"
    assert window2.window_index == 0
    assert window2.duration_ms == 1000.0
    assert window2.pcm_data.shape == (gateway.window_size_samples,)
    assert window2.pcm_data.dtype == np.float32

def test_audio_gateway_upload_file():
    gateway = AudioGateway()
    
    # Generate 1 second of random audio (sine wave)
    import soundfile as sf
    import io
    
    t = np.linspace(0, 1.0, 16000)
    y = 0.5 * np.sin(2 * np.pi * 440.0 * t)
    
    # Save to wav in memory
    buf = io.BytesIO()
    sf.write(buf, y, 16000, format='WAV', subtype='PCM_16')
    file_bytes = buf.getvalue()
    
    canonical_audio = gateway.process_uploaded_file(file_bytes, "test.wav")
    assert canonical_audio.pcm_data.shape == (16000,)
    assert canonical_audio.pcm_data.dtype == np.float32
    assert canonical_audio.duration_ms == 1000.0
    assert canonical_audio.quality is not None
    assert canonical_audio.vad is not None
    assert canonical_audio.spectral is not None
    # Should be close to original
    assert np.all(np.abs(canonical_audio.pcm_data) <= 1.0)
