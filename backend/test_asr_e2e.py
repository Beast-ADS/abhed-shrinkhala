import asyncio
import httpx
from pathlib import Path
import json
import time

async def main():
    base_url = "http://localhost:8000"
    
    # Files to test
    files_to_test = [
        "demo-genuine-01.wav",
        "demo-digital-arrest-01.wav"
    ]
    
    assets_dir = Path("demo_assets/audio")
    
    print("=======================================")
    print("ASR END-TO-END VALIDATION SCRIPT")
    print("=======================================\n")
    
    async with httpx.AsyncClient(timeout=30.0) as client:
        for filename in files_to_test:
            path = assets_dir / filename
            if not path.exists():
                print(f"Skipping {filename}, file not found")
                continue
                
            print(f"--- Testing {filename} ---")
            
            with open(path, "rb") as f:
                start_t = time.time()
                # Do NOT send a transcript. Let ASR do it.
                resp = await client.post(
                    f"{base_url}/api/call/upload",
                    files={"file": (filename, f, "audio/wav")}
                )
                duration = time.time() - start_t
                
            if resp.status_code == 200:
                data = resp.json()
                print(f"Status: SUCCESS ({duration:.2f}s latency)")
                
                # Check for our new telemetry fields
                transcript = data.get("transcript", "MISSING")
                t_status = data.get("transcript_status", "MISSING")
                
                print(f"ASR Status: {t_status}")
                print(f"Transcript: {transcript}")
                
                risk = data.get("risk", {}).get("score", 0)
                level = data.get("risk", {}).get("level", "unknown")
                attack = data.get("attack_classification", {}).get("primary_attack_type", "GENUINE_CALL")
                
                print(f"Final Risk: {risk} ({level})")
                print(f"Classification: {attack}")
                print("Context Contributions:")
                
                for c in data.get("contributions", []):
                    print(f"  - Component: {c.get('component', c.get('signal', 'unknown'))} | Score: {c.get('score')} | Risk Adj: {c.get('risk_adjustment')}")
                        
                print("\n")
            else:
                print(f"Status: FAILED {resp.status_code}")
                print(resp.text)
                print("\n")

if __name__ == "__main__":
    asyncio.run(main())
