"""Load API keys from the repo's .env (or the environment). Keys are returned, never printed.

    from lib.keys import key
    token = key("APIFY_TOKEN")          # exits with a setup hint when missing
"""
import os, sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
_loaded = False

def _load():
    global _loaded
    if _loaded: return
    f = ROOT / ".env"
    if f.exists():
        for line in f.read_text().splitlines():
            line = line.strip()
            if not line or line.startswith("#") or "=" not in line: continue
            k, v = line.split("=", 1)
            os.environ.setdefault(k.strip(), v.strip().strip('"').strip("'"))
    _loaded = True

def key(name, required=True):
    _load()
    v = os.environ.get(name, "")
    if not v and required:
        sys.exit(f"Missing {name}. Add it to .env (see .env.example) or run ./machine setup")
    return v
