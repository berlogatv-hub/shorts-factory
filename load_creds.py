"""Expands base64 secrets from GitHub Actions into client_secret.json and token.json."""
import base64
import os
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent

for env, name in (("YT_CLIENT_SECRET", "client_secret.json"), ("YT_TOKEN", "token.json")):
    raw = (os.environ.get(env) or "").strip()
    if raw:
        (ROOT / name).write_bytes(base64.b64decode(raw))
        print("ok:", name)
    else:
        print("empty:", env)
