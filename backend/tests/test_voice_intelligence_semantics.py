import numpy as np
import pytest
from app.voice_intelligence import AASISTInference
from tests.test_voice_intelligence import dummy_canonical_audio

class MockONNXSession:
    def __init__(self, mock_logits):
        self.mock_logits = mock_logits

    def get_inputs(self):
        class MockInput:
            name = "input"
        return [MockInput()]

    def run(self, output_names, input_feed):
        return [self.mock_logits]


def test_aasist_semantics_genuine(dummy_canonical_audio):
    """
    Test that when the model outputs a strongly dominant Class 0 (Index 0),
    the system correctly interprets it as highly GENUINE (low spoof).
    """
    engine = AASISTInference(model_path="dummy")
    # Inject mock session
    engine.session = MockONNXSession(np.array([[4.0, -4.0]]))
    engine.buffers["session_gen"] = np.zeros(64600, dtype=np.float32)
    
    res = engine.process_window("session_gen", dummy_canonical_audio)
    
    assert res.detector_status.value == "analyzed"
    assert res.genuine_score > 0.99
    assert res.spoof_score < 0.01

def test_aasist_semantics_spoof(dummy_canonical_audio):
    """
    Test that when the model outputs a strongly dominant Class 1 (Index 1),
    the system correctly interprets it as highly SPOOFED (low genuine).
    """
    engine = AASISTInference(model_path="dummy")
    # Inject mock session
    engine.session = MockONNXSession(np.array([[-4.0, 4.0]]))
    engine.buffers["session_spoof"] = np.zeros(64600, dtype=np.float32)
    
    res = engine.process_window("session_spoof", dummy_canonical_audio)
    
    assert res.detector_status.value == "analyzed"
    assert res.spoof_score > 0.99
    assert res.genuine_score < 0.01
