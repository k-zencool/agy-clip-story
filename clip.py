#!/usr/bin/env python3
"""Entry point. `python3 clip.py setup` once, then `python3 clip.py help`. Standard library only."""
import os, subprocess, sys
for s in (sys.stdout, sys.stderr): s.reconfigure(encoding="utf-8", errors="replace")
ROOT = os.path.dirname(os.path.abspath(__file__)); V = os.path.join(ROOT, ".venv")
PY = os.path.join(V, "Scripts", "python.exe") if os.name == "nt" else os.path.join(V, "bin", "python")
OK = os.path.join(V, "ready")
def pip(*a): subprocess.run([PY, "-m", "pip", "install", "-q", "--disable-pip-version-check", *a], check=True)
if sys.argv[1:2] == ["setup"]:
    if sys.version_info < (3, 10): sys.exit("Python 3.10 or newer is needed")
    if not os.path.exists(PY): print("making .venv", flush=True); subprocess.run([sys.executable, "-m", "venv", V], check=True)
    print("installing Python packages", flush=True); pip("-U", "-r", os.path.join(ROOT, "requirements.txt"));
    try: pip("--no-deps", "https://github.com/Leonxlnx/earshot/archive/refs/tags/v1.0.0.zip")   # sound library, MIT; its numba is optional and has no build for some machines
    except subprocess.CalledProcessError: print("sound library not installed: using the simple built-in sounds", flush=True)
    open(OK, "w").close()
elif not os.path.exists(OK): sys.exit("Not set up yet. Run: python3 clip.py setup")
sys.exit(subprocess.run([PY, os.path.join(ROOT, "engine", "cli.py"), *sys.argv[1:]], env={**os.environ, "PYTHONUTF8": "1"}).returncode)
