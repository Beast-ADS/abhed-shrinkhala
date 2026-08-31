"""
Parakh Voice v2.0 — SIH Environment Readiness Checker
PROMPT 15
"""
import os
import sys
import importlib
from pathlib import Path

backend_dir = Path(__file__).resolve().parent

def check_environment():
    print("=" * 60)
    print("PARAKH VOICE v2.0 — SIH ENVIRONMENT VERIFICATION")
    print("=" * 60)
    
    all_ready = True
    
    # 1. Python Version
    py_ver = sys.version_info
    print(f"\n[1] Python Runtime: {py_ver.major}.{py_ver.minor}.{py_ver.micro}")
    if py_ver.major >= 3 and py_ver.minor >= 10:
        print("    -> PASS (Python >= 3.10)")
    else:
        print("    -> WARN: Recommended Python 3.10+")
        all_ready = False

    # 2. Package Dependencies
    print("\n[2] Required Packages:")
    packages = [
        ("fastapi", "FastAPI"),
        ("uvicorn", "Uvicorn"),
        ("onnxruntime", "ONNX Runtime"),
        ("numpy", "NumPy"),
        ("scipy", "SciPy"),
        ("soundfile", "SoundFile"),
        ("pydantic", "Pydantic"),
        ("motor", "Motor (Async MongoDB)")
    ]
    for pkg_name, display in packages:
        try:
            mod = importlib.import_module(pkg_name)
            ver = getattr(mod, "__version__", "installed")
            print(f"    - {display:22s}: OK ({ver})")
        except ImportError:
            print(f"    - {display:22s}: MISSING")
            all_ready = False

    # 3. Core ONNX AI Models
    print("\n[3] AI Model Checkpoints:")
    models = [
        ("AASIST-L (Deepfake)", backend_dir / "models" / "aasist-l.onnx"),
        ("ECAPA-TDNN (Speaker)", backend_dir / "models" / "ecapa-tdnn.onnx")
    ]
    for name, path in models:
        if path.exists() and path.is_file():
            size_mb = path.stat().st_size / (1024 * 1024)
            print(f"    - {name:24s}: FOUND ({size_mb:.2f} MB)")
        else:
            print(f"    - {name:24s}: NOT FOUND at {path.name}")
            all_ready = False

    # 4. Required Directories
    print("\n[4] Application Directories:")
    dirs = [
        ("Data Directory", backend_dir / "data"),
        ("Demo Assets Directory", backend_dir / "demo_assets" / "audio"),
        ("Static Assets Directory", backend_dir / "app" / "static")
    ]
    for name, path in dirs:
        path.mkdir(parents=True, exist_ok=True)
        print(f"    - {name:24s}: OK ({path.resolve()})")

    # 5. MongoDB Reachability (Optional / Non-blocking)
    print("\n[5] Persistence Layer (MongoDB):")
    try:
        import pymongo
        client = pymongo.MongoClient("mongodb://localhost:27017/", serverSelectionTimeoutMS=1000)
        client.admin.command('ping')
        print("    - MongoDB Connection   : REACHABLE (Live Persistent Mode Active)")
    except Exception:
        print("    - MongoDB Connection   : INACTIVE (Graceful In-Memory Degraded Mode Active)")
        print("      Note: Full persistence requires local MongoDB on port 27017.")

    # 6. Overall Status
    print("\n" + "=" * 60)
    if all_ready:
        print("OVERALL ENVIRONMENT STATUS: READY FOR SIH DEMO")
    else:
        print("OVERALL ENVIRONMENT STATUS: NOT READY (Check missing items above)")
    print("=" * 60)
    return all_ready

if __name__ == "__main__":
    check_environment()
