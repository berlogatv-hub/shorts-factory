from __future__ import annotations

import random
from datetime import datetime, timedelta, timezone

import yaml

from src.config import ROOT


def _load(name: str) -> dict:
    with open(ROOT / "content" / name, encoding="utf-8") as f:
        return yaml.safe_load(f)


def _parse(iso: str | None):
    if not iso:
        return None
    try:
        dt = datetime.fromisoformat(iso.replace("Z", "+00:00"))
        if dt.tzinfo is None:
            dt = dt.replace(tzinfo=timezone.utc)
        return dt
    except Exception:
        return None


class ScriptGen:
    def __init__(self, cfg: dict, state: dict, seed: int | None = None):
        self.cfg = cfg
        self.state = state
        self.rng = random.Random(seed)
        self.jokes = _load("jokes.yaml")["jokes"]
        phrases = _load("phrases.yaml")
        self.hooks = phrases["hooks"]
        self.outros = phrases["outros"]
        self.adlibs = phrases.get("adlibs", [])

    def _pick_joke(self) -> dict:
        now = datetime.now(timezone.utc)
        cooldown = timedelta(days=float(self.cfg["content"].get("cooldown_days", 14)))
        used = self.state.get("jokes", {})
        fresh = []
        for j in self.jokes:
            last = _parse(used.get(j["id"], {}).get("last"))
            if last is None or (now - last) >= cooldown:
                fresh.append(j)
        if fresh:
            return self.rng.choice(fresh)
        ordered = sorted(self.jokes, key=lambda j: used.get(j["id"], {}).get("last") or "")
        return self.rng.choice(ordered[: max(1, len(ordered) // 3)])

    def _pick_phrase(self, phrases: list[str], recent_key: str, memory: int) -> str:
        recent = self.state.get(recent_key, [])[-memory:]
        pool = [p for p in phrases if p not in recent] or phrases
        choice = self.rng.choice(pool)
        recent.append(choice)
        self.state[recent_key] = recent[-(memory * 3):]
        return choice

    def generate(self) -> dict:
        joke = self._pick_joke()
        hook_mem = int(self.cfg["content"].get("hook_memory", 8))
        hook = self._pick_phrase(self.hooks, "recent_hooks", hook_mem)
        outro = self._pick_phrase(self.outros, "recent_outros", 5)

        beats = [
            {"role": "hook", "text": hook},
            {"role": "setup", "text": joke["setup"]},
            {"role": "punch", "text": joke["punch"]},
        ]
        if self.adlibs:
            beats.append({"role": "adlib", "text": self._pick_phrase(self.adlibs, "recent_adlibs", 6)})

        words_total = sum(len(b["text"].split()) for b in beats)
        guard = 0
        while self.adlibs and words_total < 44 and guard < 1:
            extra = self._pick_phrase(self.adlibs, "recent_adlibs", 6)
            beats.insert(len(beats) - 1, {"role": "adlib", "text": extra})
            words_total += len(extra.split())
            guard += 1

        beats.append({"role": "outro", "text": outro})

        return {
            "joke_id": joke["id"],
            "tag": joke.get("tag", ""),
            "title": joke["title"],
            "beats": beats,
            "text": " ".join(b["text"] for b in beats),
        }

    def commit(self, joke_id: str) -> None:
        now = datetime.now(timezone.utc).isoformat(timespec="seconds")
        rec = self.state.setdefault("jokes", {}).setdefault(joke_id, {"count": 0})
        rec["last"] = now
        rec["count"] = int(rec.get("count", 0)) + 1
