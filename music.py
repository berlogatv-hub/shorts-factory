from __future__ import annotations

import wave

import numpy as np

SR = 44100
CHORDS = [(57, 60, 64, 69), (53, 57, 60, 65), (60, 64, 67, 72), (55, 59, 62, 67)]


def make_music(path, duration: float, seed: int = 0):
    rng = np.random.default_rng(seed)
    n = int(SR * (duration + 0.5))
    t = np.arange(n, dtype=np.float64) / SR
    out = np.zeros(n, dtype=np.float64)

    bar = 4.0
    xfade = 1.0
    pos = 0.0
    idx = 0
    while pos < duration:
        chord = CHORDS[idx % len(CHORDS)]
        seg_len = bar + xfade
        s0 = int(pos * SR)
        s1 = min(n, int((pos + seg_len) * SR))
        if s1 <= s0:
            break
        tt = np.arange(s1 - s0, dtype=np.float64) / SR
        seg = np.zeros(s1 - s0, dtype=np.float64)
        for m in chord:
            f = 440.0 * 2 ** ((m - 69) / 12.0)
            seg += np.sin(2 * np.pi * f * tt + rng.uniform(0, 6.28)) * 0.25
            seg += np.sin(2 * np.pi * f * 1.005 * tt) * 0.12
        env = np.minimum(1.0, tt / 0.6) * np.clip((seg_len - tt) / xfade, 0.0, 1.0)
        out[s0:s1] += seg * env
        pos += bar
        idx += 1

    peak = np.max(np.abs(out)) + 1e-9
    out = out / peak * 0.5
    out *= 0.8 + 0.2 * np.sin(2 * np.pi * 0.1 * t)
    fade = int(SR * 1.0)
    if fade < len(out):
        out[:fade] *= np.linspace(0, 1, fade)
        out[-fade:] *= np.linspace(1, 0, fade)

    pcm = (np.clip(out, -1.0, 1.0) * 32767).astype(np.int16)
    with wave.open(str(path), "w") as w:
        w.setnchannels(1)
        w.setsampwidth(2)
        w.setframerate(SR)
        w.writeframes(pcm.tobytes())
    return path
