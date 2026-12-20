from __future__ import annotations

import json

from src.config import ROOT

STATE_PATH = ROOT / "state" / "state.json"

DEFAULT = {"jokes": {}, "recent_hooks": [], "recent_outros": [], "recent_adlibs": [], "posts": [], "stats": {}}


def load_state() -> dict:
    if STATE_PATH.exists():
        try:
            data = json.loads(STATE_PATH.read_text(encoding="utf-8"))
        except Exception:
            data = {}
    else:
        data = {}
    for k, v in DEFAULT.items():
        data.setdefault(k, v)
    return data


def save_state(state: dict) -> None:
    STATE_PATH.parent.mkdir(parents=True, exist_ok=True)
    tmp = STATE_PATH.with_suffix(".tmp")
    tmp.write_text(json.dumps(state, ensure_ascii=False, indent=2), encoding="utf-8")
    tmp.replace(STATE_PATH)
