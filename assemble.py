from __future__ import annotations

import json
import random
from pathlib import Path

from captions import build_ass, chunk_words
from config import ROOT
from music import make_music
from util import ffmpeg_bin, probe_duration, run
from visuals import STYLES, make_background
from voice import synthesize


def align_beats(texts: list[str], words: list[dict], full_text: str, duration: float) -> list[tuple[float, float]]:
    spans = []
    pos = 0
    for b in texts:
        spans.append((pos, pos + len(b)))
        pos += len(b) + 1

    per_beat: list[list[dict]] = [[] for _ in texts]
    cursor = 0
    for w in words:
        idx = full_text.find(w["text"], cursor)
        if idx < 0:
            idx = cursor
        bi = len(texts) - 1
        for i, (s, e) in enumerate(spans):
            if s <= idx < e:
                bi = i
                break
        per_beat[bi].append(w)
        cursor = idx + len(w["text"])

    starts = [0.0]
    for i in range(1, len(texts)):
        ws = per_beat[i]
        st = ws[0]["start"] if ws else starts[-1]
        starts.append(max(st, starts[-1] + 0.05))

    bounds = starts + [max(duration, starts[-1] + 0.2)]
    return [(bounds[i], bounds[i + 1]) for i in range(len(texts))]


def video_clips() -> list[Path]:
    """Gameplay clips from the project root: bg1.mp4, bg2.mp4, ..."""
    clips: list[Path] = []
    for ext in ("mp4", "mov", "webm", "mkv", "m4v"):
        clips += sorted(ROOT.glob(f"bg*.{ext}"))
    return clips


def make_video_background(clips, work: Path, total: float, W: int, H: int, FPS: int, seed: int) -> Path:
    """Cuts a random gameplay clip into a WxH background video of length total (looped, muted)."""
    rng = random.Random(seed)
    clip = rng.choice(clips)
    offset = 0.0
    try:
        dur = probe_duration(clip)
        if dur > 15:
            offset = rng.uniform(0.0, dur - 10.0)
    except Exception:
        pass
    out = work / "bg.mp4"
    cmd = [ffmpeg_bin(), "-y", "-hide_banner", "-loglevel", "error", "-stream_loop", "-1"]
    if offset > 0:
        cmd += ["-ss", f"{offset:.2f}"]
    cmd += [
        "-i", str(clip),
        "-t", f"{total:.3f}",
        "-vf", f"scale={W}:{H}:force_original_aspect_ratio=increase,crop={W}:{H},fps={FPS},format=yuv420p,setsar=1",
        "-an", "-c:v", "libx264", "-preset", "veryfast", "-crf", "20",
        str(out),
    ]
    run(cmd, cwd=work)
    return out


def render(script: dict, cfg: dict, out_dir, seed: int | None = None) -> dict:
    out_dir = Path(out_dir)
    out_dir.mkdir(parents=True, exist_ok=True)
    work = out_dir / "work"
    work.mkdir(exist_ok=True)

    V = cfg["video"]
    FPS = int(V.get("fps", 30))
    W = int(V.get("width", 1080))
    H = int(V.get("height", 1920))
    seed = seed if seed is not None else random.randint(0, 99 * 99)
    rng = random.Random(seed)

    beats = script["beats"]
    texts = [b["text"] for b in beats]
    full_text = " ".join(texts)

    vc = cfg["voice"]
    words = synthesize(full_text, vc["name"], vc.get("rate", "+0%"), vc.get("pitch", "+0Hz"), work / "voice.mp3")
    duration = probe_duration(work / "voice.mp3")

    beats_times = align_beats(texts, words, full_text, duration)
    segs = [{"start": s, "end": e, "role": beats[i]["role"]} for i, (s, e) in enumerate(beats_times)]

    merged = []
    for seg in segs:
        if merged and (seg["end"] - seg["start"] < 1.5 or merged[-1]["end"] - merged[-1]["start"] < 1.5):
            merged[-1]["end"] = seg["end"]
        else:
            merged.append(dict(seg))
    segs = merged

    target_frames = max(1, round(duration * FPS))
    frames = [max(1, round((sg["end"] - sg["start"]) * FPS)) for sg in segs]
    diff = target_frames - sum(frames)
    frames[-1] += diff
    if frames[-1] < 1:
        frames[-2] += frames[-1] - 1
        frames[-1] = 1
    total = sum(frames) / FPS

    clips = video_clips()
    video_bg = bool(clips)

    if video_bg:
        make_video_background(clips, work, total, W, H, FPS, seed)
    else:
        warm = [k for k in STYLES if k in ("arcade", "sunset")]
        for i, (sg, n) in enumerate(zip(segs, frames)):
            pool = warm if sg["role"] == "punch" else list(STYLES)
            style = rng.choice(pool)
            make_background(style, seed + i * 7919, (W * 2, H * 2)).save(work / f"bg{i}.png")

    chunks = chunk_words(
        words,
        int(V.get("subtitle_max_chars", 18)),
        int(V.get("subtitle_max_words", 4)),
        hard_breaks=[s["start"] for s in segs][1:],
    )
    for c in chunks:
        c["end"] = min(c["end"], total)
        if c["start"] >= total:
            c["start"] = max(0.0, total - 0.3)
    build_ass(chunks, work / "subs.ass", total, banner=cfg["channel"].get("banner"), width=W, height=H)

    music_on = bool(V.get("music", True))
    if music_on:
        make_music(work / "music.wav", total, seed=seed)

    cmd = [ffmpeg_bin(), "-y", "-hide_banner", "-loglevel", "error"]
    chains: list[str] = []

    if video_bg:
        cmd += ["-i", "bg.mp4", "-i", "voice.mp3"]
        if music_on:
            cmd += ["-i", "music.wav"]
        chains.append("[0:v]fade=t=in:st=0:d=0.25,ass=subs.ass[vout]")
        voice_idx = 1
    else:
        for i in range(len(segs)):
            cmd += ["-i", f"bg{i}.png"]
        cmd += ["-i", "voice.mp3"]
        if music_on:
            cmd += ["-i", "music.wav"]
        for i, n in enumerate(frames):
            d = n / FPS
            inc = 0.10 / max(1, n)
            z = f"1+{inc:.6f}*on" if i % 2 == 0 else f"1.10-{inc:.6f}*on"
            chains.append(
                f"[{i}:v]zoompan=z='{z}':x='iw/2-(iw/zoom/2)':y='ih/2-(ih/zoom/2)'"
                f":d={n}:s={W}x{H}:fps={FPS},"
                f"fade=t=in:st=0:d=0.25,"
                f"fade=t=out:st={max(0.0, d - 0.25):.3f}:d=0.25,"
                f"format=yuv420p,setsar=1[v{i}]"
            )
        v_in = "".join(f"[v{i}]" for i in range(len(segs)))
        chains.append(f"{v_in}concat=n={len(segs)}:v=1:a=0[vcat]")
        chains.append("[vcat]ass=subs.ass[vout]")
        voice_idx = len(segs)

    chains.append(f"[{voice_idx}:a]loudnorm=I=-16:TP=-1.5:LRA=11,aresample=44100[voc]")
    if music_on:
        chains.append(f"[{voice_idx + 1}:a]volume={V.get('music_volume_db', -22)}dB,atrim=0:{total:.3f},asetpts=N/SR/TB[mus]")
        chains.append("[voc][mus]amix=inputs=2:duration=first:normalize=0[aout]")
    else:
        chains.append("[voc]anull[aout]")

    out_mp4 = (out_dir / "video.mp4").resolve()
    cmd += [
        "-filter_complex", ";".join(chains),
        "-map", "[vout]", "-map", "[aout]",
        "-c:v", "libx264", "-preset", "veryfast", "-crf", "20",
        "-pix_fmt", "yuv420p", "-r", str(FPS),
        "-c:a", "aac", "-b:a", "160k", "-ar", "44100",
        "-t", f"{total:.3f}", "-movflags", "+faststart",
        str(out_mp4),
    ]
    run(cmd, cwd=work)

    meta = {
        "video": str(out_mp4),
        "duration": round(total, 2),
        "joke_id": script.get("joke_id"),
        "title": script.get("title"),
        "background": "video" if video_bg else "neon",
        "segments": [{"role": s["role"], "start": round(s["start"], 2), "end": round(s["end"], 2)} for s in segs],
        "words": len(words),
        "chunks": len(chunks),
    }
    (out_dir / "meta.json").write_text(json.dumps(meta, ensure_ascii=False, indent=2), encoding="utf-8")
    return meta
