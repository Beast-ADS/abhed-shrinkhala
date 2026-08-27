import os
import sys
import time
import numpy as np
from huggingface_hub import hf_hub_download
import onnxruntime as ort

def benchmark_model():
    print("="*50)
    print("AASIST-L ONNX LOCAL VALIDATION BENCHMARK")
    print("="*50)
    
    # Check Environment
    print(f"Python: {sys.version}")
    
    repo_id = "SpeechAntiSpoofingBenchmarks/AASIST-L"
    
    # 1. Download Model
    print("\n[1] Downloading ONNX model from HuggingFace Hub...")
    t0 = time.time()
    try:
        onnx_path = hf_hub_download(repo_id=repo_id, filename="aasist-l.onnx")
    except Exception as e:
        print(f"Download failed: {e}")
        sys.exit(1)
        
    print(f"Downloaded files in {time.time()-t0:.2f}s")
    
    # 2. Load Model
    print("\n[2] Loading ONNX Inference Session...")
    try:
        session = ort.InferenceSession(onnx_path)
        input_name = session.get_inputs()[0].name
        input_shape = session.get_inputs()[0].shape
        output_name = session.get_outputs()[0].name
        print(f"Model loaded successfully.")
        print(f"Expected Input Name: {input_name}")
        print(f"Expected Input Shape: {input_shape}")
    except Exception as e:
        print(f"ONNX Session failed: {e}")
        sys.exit(1)

    # 3. Validation Procedure (Dummy Audio)
    # AASIST input is strictly 64600 samples
    print("\n[3] Running Inference...")
    sample_rate = 16000
    num_samples = 64600
    duration_sec = num_samples / sample_rate
    
    print(f"Generating {duration_sec}s dummy audio (sine wave)...")
    print("WARNING: This is for latency benchmarking. Do NOT use random/sine noise to evaluate accuracy!")
    t = np.linspace(0, duration_sec, num_samples, endpoint=False)
    # create shape (1, 64600) float32 array
    audio_np = (0.5 * np.sin(2 * np.pi * 440 * t)).astype(np.float32)
    
    # In ONNX, if input_shape expects [batch, length], we must reshape.
    # We will try both [1, 64600] and [64600] based on what the shape expects.
    actual_shape = (1, num_samples) if len(input_shape) > 1 else (num_samples,)
    audio_np = audio_np.reshape(actual_shape)

    # Warmup
    print("Running warmup pass...")
    try:
        _ = session.run([output_name], {input_name: audio_np})
    except Exception as e:
        print(f"Warmup failed. Exception: {e}")
        sys.exit(1)
            
    # Measure Latency
    print("Measuring inference latency over 10 iterations...")
    latencies = []
    for i in range(10):
        t0 = time.time()
        output = session.run([output_name], {input_name: audio_np})
        latencies.append((time.time() - t0) * 1000)
            
    avg_latency = sum(latencies) / len(latencies)
    print(f"Average Inference Latency: {avg_latency:.2f} ms")
    
    # Output Semantics
    print(f"\nRaw Model Output: {output}")
    logits = output[0]
    print(f"Output Shape: {logits.shape}")
    
    # Assuming logits[0] is spoof and logits[1] is bonafide based on standard AASIST
    if logits.shape[-1] == 2:
        print("Semantics: Logits [Spoof, Bona Fide]")
        # softmax
        exp_x = np.exp(logits - np.max(logits))
        probs = exp_x / exp_x.sum(axis=-1, keepdims=True)
        print(f"Softmax Probabilities: {probs}")
    
    print("\nBENCHMARK SUCCESSFUL.")

if __name__ == "__main__":
    benchmark_model()
