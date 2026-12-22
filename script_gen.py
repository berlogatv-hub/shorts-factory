from __future__ import annotations

import random
from datetime import datetime, timedelta, timezone

import yaml

from config import ROOT


def _load(name: str) -> dict:
    with open(ROOT / name, encoding="utf-8") as f:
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
        self.transitions = phrases.get("transitions", [])

    def _pick_joke(self, exclude: list[str] | None = None) -> dict:
        exclude = set(exclude or [])
        pool = [j for j in self.jokes if j["id"] not in exclude] or self.jokes
        now = datetime.now(timezone.utc)
        cooldown = timedelta(days=float(self.cfg["content"].get("cooldown_days", 14)))
        used = self.state.get("jokes", {})
        fresh = []
        for j in pool:
            last = _parse(used.get(j["id"], {}).get("last"))
            if last is None or (now - last) >= cooldown:
                fresh.append(j)
        if fresh:
            return self.rng.choice(fresh)
        ordered = sorted(pool, key=lambda j: used.get(j["id"], {}).get("last") or "")
        return self.rng.choice(ordered[: max(1, len(ordered) // 3)])

    def _pick_phrase(self, phrases: list[str], recent_key: str, memory: int) -> str:
        recent = self.state.get(recent_key, [])[-memory:]
        pool = [p for p in phrases if p not in recent] or phrases
        choice = self.rng.choice(pool)
        recent.append(choice)
        self.state[recent_key] = recent[-(memory * 3):]
        return choice

    def generate(self) -> dict:
        content = self.cfg["content"]
        hook_mem = int(content.get("hook_memory", 8))
        hook = self._pick_phrase(self.hooks, "recent_hooks", hook_mem)
        outro = self._pick_phrase(self.outros, "recent_outros", 5)

        target = int(content.get("target_words", 0))
        max_jokes = int(content.get("max_jokes", 1 if target <= 0 else 6))

        beats = [{"role": "hook", "text": hook}]
        words = len(hook.split()) + len(outro.split())
        used: list[dict] = []

        while len(used) < max_jokes:
            joke = self._pick_joke(exclude=[j["id"] for j in used])
            used.append(joke)
            beats.append({"role": "setup", "text": joke["setup"]})
            beats.append({"role": "punch", "text": joke["punch"]})
            words += len(joke["setup"].split()) + len(joke["punch"].split())

            if self.adlibs:
                adlib = self._pick_phrase(self.adlibs, "recent_adlibs", 6)
                beats.append({"role": "adlib", "text": adlib})
                words += len(adlib.split())

            if words >= target:
                break
            if len(used) >= max_jokes:
                break
            if self.transitions:
                tr = self._pick_phrase(self.transitions, "recent_transitions", 4)
                beats.append({"role": "transition", "text": tr})
                words += len(tr.split())

        beats.append({"role": "outro", "text": outro})
        ids = [j["id"] for j in used]
        return {
            "joke_id": "+".join(ids),
            "tag": used[0].get("tag", ""),
            "title": used[0]["title"],
            "beats": beats,
            "text": " ".join(b["text"] for b in beats),
        }

    def commit(self, joke_ids) -> None:
        if isinstance(joke_ids, str):
            joke_ids = [j for j in joke_ids.split("+") if j]
        now = datetime.now(timezone.utc).isoformat(timespec="seconds")
        for jid in joke_ids:
            rec = self.state.setdefault("jokes", {}).setdefault(jid, {"count": 0})
            rec["last"] = now
            rec["count"] = int(rec.get("count", 0)) + 1
