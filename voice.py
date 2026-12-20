from __future__ import annotations

import asyncio
import time
from pathlib import Path

import edge_tts


async def _stream(text: str, voice: str, rate: str, pitch: str, path: Path) -> list[dict]:
    communicate = edge_tts.Communicate(
        text, voice, rate=rate, pitch=pitch, boundary="WordBoundary"
    )
    words: list[dict] = []
    with open(path, "wb") as f:
        async for chunk in communicate.stream():
            if chunk["type"] == "audio":
                f.write(chunk["data"])
            elif chunk["type"] == "WordBoundary":
                words.append(
                    {
                        "start": chunk["offset"] / 1e7,
                        "end": (chunk["offset"] + chunk["duration"]) / 1e7,
                        "text": chunk["text"],
                    }
                )
    return words


def synthesize(text: str, voice: str, rate: str, pitch: str, out_path, retries: int = 4) -> list[dict]:
    out_path = Path(out_path)
    last = None
    for attempt in range(retries):
        try:
            words = asyncio.run(_stream(text, voice, rate, pitch, out_path))
            if words:
                return words
            last = RuntimeError("edge-tts returned audio without word boundaries")
        except Exception as exc:
            last = exc
        time.sleep(2 + 2 * attempt)
    raise RuntimeError(f"edge-tts failed to voice the text: {last}")
