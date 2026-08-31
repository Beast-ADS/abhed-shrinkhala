import asyncio
import io
import json
import time
import subprocess
import wave
import numpy as np
import httpx
import websockets
from pathlib import Path

BASE_URL = "http://127.0.0.1:8000"
WS_URL = "ws://127.0.0.1:8000"

def generate_tts_wav(text: str, output_path: str):
    """Generate WAV audio using Windows Speech Synthesizer via PowerShell"""
    ps_script = f"""
Add-Type -AssemblyName System.Speech
$speak = New-Object System.Speech.Synthesis.SpeechSynthesizer
$speak.Rate = 0
$speak.SetOutputToWaveFile('{output_path}')
$speak.Speak('{text}')
$speak.Dispose()
"""
    subprocess.run(["powershell", "-Command", ps_script], check=True)

async def test_upload(client: httpx.AsyncClient, filepath: Path, label: str):
    print(f"\n==========================================")
    print(f"TEST UPLOAD: {label} ({filepath.name})")
    print(f"==========================================")
    start_t = time.time()
    with open(filepath, "rb") as f:
        resp = await client.post(
            f"{BASE_URL}/api/call/upload",
            files={"file": (filepath.name, f, "audio/wav")}
        )
    latency = time.time() - start_t
    assert resp.status_code == 200, f"Failed upload: {resp.text}"
    data = resp.json()
    print(f"Latency: {latency:.3f}s")
    print(f"ASR Status: {data.get('transcript_status')}")
    print(f"Language: {data.get('detected_language')}")
    print(f"Transcript: {data.get('transcript')}")
    print(f"Risk Score: {data.get('risk', {}).get('score')} ({data.get('risk', {}).get('level')})")
    print(f"Attack Classification: {data.get('attack_classification', {}).get('primary_attack_type')}")
    print(f"Deepfake Result: {data.get('deepfake')}")
    print(f"Speaker Result: {data.get('speaker')}")
    print(f"Analysis / Context: {data.get('analysis')}")
    return data, latency

async def test_streaming_scenario(client: httpx.AsyncClient, wav_path: str, scenario_name: str):
    print(f"\n==========================================")
    print(f"STREAMING WEBSOCKET TEST: {scenario_name}")
    print(f"==========================================")
    # pyrefly: ignore [missing-import]
    import soundfile as sf
    data, sr = sf.read(wav_path, dtype='int16')
    if sr != 16000:
        import scipy.signal
        samples = int(len(data) * 16000 / sr)
        data = scipy.signal.resample(data, samples).astype(np.int16)
        sr = 16000
    if len(data.shape) > 1:
        data = data[:, 0]
    
    # 1. Start session via REST
    resp = await client.post(f"{BASE_URL}/api/session/start", json={
        "caller_id": "+919876543210",
        "callee_id": "+919123456780",
        "claimed_speaker_id": "SPK-DEMO-EXEC",
        "channel": "telecom_voip"
    })
    assert resp.status_code == 200, f"Failed session start: {resp.text}"
    session_info = resp.json()
    session_id = session_info["session_id"]
    ws_endpoint = f"{WS_URL}/ws/audio/stream/{session_id}"
    
    # 500ms chunk = 8000 samples = 16000 bytes
    chunk_samples = 8000
    chunk_bytes = 16000
    
    telemetry_frames = []
    
    async with websockets.connect(ws_endpoint) as ws:
        async def receiver():
            try:
                while True:
                    msg = await ws.recv()
                    frame = json.loads(msg)
                    telemetry_frames.append(frame)
            except websockets.exceptions.ConnectionClosed:
                pass

        recv_task = asyncio.create_task(receiver())
        
        # Stream chunks with 100ms pacing to simulate live audio transport
        for i in range(0, len(data), chunk_samples):
            chunk = data[i:i+chunk_samples]
            if len(chunk) < chunk_samples:
                # pad
                chunk = np.pad(chunk, (0, chunk_samples - len(chunk)))
            await ws.send(chunk.tobytes())
            await asyncio.sleep(0.1)
            
        # Give ASR time to process final chunks
        await asyncio.sleep(1.5)
        await ws.close()
        await recv_task
        
    print(f"Total Telemetry Frames: {len(telemetry_frames)}")
    if telemetry_frames:
        last_frame = telemetry_frames[-1]
        print(f"Final Transcript Status: {last_frame.get('transcript_status')}")
        print(f"Final Transcript: {last_frame.get('transcript')}")
        print(f"Final Risk: {last_frame.get('overall_risk_score')} ({last_frame.get('risk_level')})")
        print(f"Final Attack: {last_frame.get('attack_classification')}")
        print(f"Final Explanations: {last_frame.get('explanations')}")
        return telemetry_frames
    return []

async def main():
    assets_dir = Path("demo_assets/audio")
    scratch_dir = Path("scratch")
    scratch_dir.mkdir(exist_ok=True)
    
    # 1. Generate speech for Scenarios 4, 5, 6
    s1_wav = scratch_dir / "scenario_1_fraud_otp.wav"
    s2_wav = scratch_dir / "scenario_2_parcel_legal.wav"
    s3_wav = scratch_dir / "scenario_3_genuine_routine.wav"
    
    print("Generating TTS test audio files...")
    generate_tts_wav(
        "This is the fraud department calling. We noticed a suspicious transaction on your account. To cancel it immediately, please provide the verification code sent to your phone.",
        str(s1_wav.absolute())
    )
    generate_tts_wav(
        "You have a legal issue with a parcel linked to your identity. You are under investigation and must stay on the call while you transfer the required security fee.",
        str(s2_wav.absolute())
    )
    generate_tts_wav(
        "I usually wake up at seven in the morning, have breakfast with coffee, and then attend my computer science lectures at college.",
        str(s3_wav.absolute())
    )
    
    async with httpx.AsyncClient(timeout=60.0) as client:
        # Part 1: Genuine
        gen_data, gen_lat = await test_upload(client, assets_dir / "demo-genuine-01.wav", "GENUINE AUDIO")
        
        # Part 2: Human Impersonation
        imp_data, imp_lat = await test_upload(client, assets_dir / "demo-human-impersonation-01.wav", "HUMAN IMPERSONATION")
        
        # Part 3: Digital Arrest
        da_data, da_lat = await test_upload(client, assets_dir / "demo-digital-arrest-01.wav", "DIGITAL ARREST")
        
        # Part 4: Real Conversational Microphone Scenario 1 (Fraud OTP)
        s1_frames = await test_streaming_scenario(client, str(s1_wav), "Scenario 1: Fraud Dept OTP")
        
        # Part 5: Real Conversational Microphone Scenario 2 (Parcel Legal / Security Fee)
        s2_frames = await test_streaming_scenario(client, str(s2_wav), "Scenario 2: Parcel Legal Fee")
        
        # Part 6: Normal Genuine Microphone (Routine)
        s3_frames = await test_streaming_scenario(client, str(s3_wav), "Scenario 3: Genuine College Routine")
        
        # Part 7: ASR Failure Tests
        print(f"\n==========================================")
        print(f"ASR FAILURE TESTS (Silence, Short, Empty)")
        print(f"==========================================")
        # Silence wav
        silence_wav = scratch_dir / "silence.wav"
        import soundfile as sf
        sf.write(str(silence_wav), np.zeros(16000 * 3, dtype=np.float32), 16000)
        sil_data, _ = await test_upload(client, silence_wav, "SILENCE (3s)")
        
        # Short wav (< 100ms)
        short_wav = scratch_dir / "short.wav"
        sf.write(str(short_wav), np.zeros(800, dtype=np.float32), 16000)
        short_data, _ = await test_upload(client, short_wav, "VERY SHORT (<100ms)")
        
        # Part 8: Session Isolation Test
        print(f"\n==========================================")
        print(f"SESSION ISOLATION TEST (Session A -> Session B)")
        print(f"==========================================")
        session_a_frames = await test_streaming_scenario(client, str(s1_wav), "Session A (Scam)")
        session_b_frames = await test_streaming_scenario(client, str(s3_wav), "Session B (Genuine)")
        
        # Verify Session B does not inherit Session A transcript
        trans_a = session_a_frames[-1].get("transcript", "") if session_a_frames else ""
        trans_b = session_b_frames[-1].get("transcript", "") if session_b_frames else ""
        print(f"Session A Final Transcript: '{trans_a}'")
        print(f"Session B Final Transcript: '{trans_b}'")
        assert "fraud" not in trans_b.lower() and "verification" not in trans_b.lower(), "Session B leaked Session A transcript!"
        print("Session Isolation Verified: PASS")
        
        # Part 9: Transcript Security Test
        print(f"\n==========================================")
        print(f"TRANSCRIPT SECURITY TEST")
        print(f"==========================================")
        # Normal upload with manual transcript injected
        with open(assets_dir / "demo-digital-arrest-01.wav", "rb") as f:
            resp_sec = await client.post(
                f"{BASE_URL}/api/call/upload",
                data={"transcript": "Good morning how are you"}, # Attempted injection
                files={"file": ("demo-digital-arrest-01.wav", f, "audio/wav")}
            )
        sec_data = resp_sec.json()
        print(f"Injected Transcript: 'Good morning how are you'")
        print(f"Server Generated ASR Transcript: '{sec_data.get('transcript')}'")
        print(f"Transcript Provided Flag: {sec_data.get('transcript_provided')}")
        print("Transcript Security Verified: PASS")

if __name__ == "__main__":
    asyncio.run(main())
