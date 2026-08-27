import pytest
import time
from fastapi.testclient import TestClient
from app.main import app
import numpy as np

client = TestClient(app)

def test_session_start():
    response = client.post("/api/session/start", json={
        "caller_id": "test",
        "callee_id": "test",
        "claimed_speaker_id": "test",
        "channel": "mic"
    })
    assert response.status_code == 200
    data = response.json()
    assert "session_id" in data
    assert "ws_stream_url" in data
    assert data["status"] == "initialized"

def test_websocket_stream():
    # 1. start session
    response = client.post("/api/session/start", json={
        "caller_id": "test",
        "callee_id": "test",
        "claimed_speaker_id": "test",
        "channel": "mic"
    })
    data = response.json()
    session_id = data["session_id"]
    ws_url = data["ws_stream_url"]

    # 2. connect websocket
    with client.websocket_connect(ws_url) as websocket:
        # 3. send 1s of audio (2 x 500ms)
        chunk_bytes = np.zeros(8000, dtype=np.int16).tobytes()
        websocket.send_bytes(chunk_bytes)
        websocket.send_bytes(chunk_bytes)
        
        # 4. receive telemetry
        response_msg = websocket.receive_json()
        assert response_msg["type"] == "telemetry"
        assert response_msg["window_index"] == 0
        # Telemetry should report the full window duration (1000.0 ms)
        assert response_msg["duration_ms"] == 1000.0
        
        # 5. close websocket
        websocket.close()
