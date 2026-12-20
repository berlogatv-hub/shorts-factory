from __future__ import annotations

from pathlib import Path


def chunk_words(
    words: list[dict],
    max_chars: int = 18,
    max_words: int = 4,
    hard_breaks: list[float] | None = None,
) -> list[dict]:
    chunks, cur = [], []
    for w in words:
        new_beat = bool(
            cur
            and hard_breaks
            and any(cur[-1]["start"] < b <= w["start"] + 1e-6 for b in hard_breaks)
        )
        cand = " ".join([x["text"] for x in cur] + [w["text"]])
        if cur and (new_beat or len(cand) > max_chars or len(cur) >= max_words):
            chunks.append(cur)
            cur = []
        cur.append(w)
    if cur:
        chunks.append(cur)

    out = []
    for i, c in enumerate(chunks):
        start = c[0]["start"]
        if i + 1 < len(chunks):
            end = chunks[i + 1][0]["start"]
        else:
            end = c[-1]["end"] + 0.4
        end = max(end, start + 0.05)
        out.append({"start": start, "end": end, "text": " ".join(x["text"] for x in c)})
    return out


def _ts(t: float) -> str:
    t = max(0.0, t)
    h = int(t // 3600)
    m = int(t % 3600 // 60)
    s = t % 60
    return f"{h}:{m:02d}:{s:05.2f}"


def _clean(text: str) -> str:
    return text.replace("{", "(").replace("}", ")").replace("\n", " ").strip()


def build_ass(
    chunks: list[dict],
    out_path,
    total: float,
    banner: str | None = None,
    width: int = 1080,
    height: int = 1920,
    font: str = "DejaVu Sans",
    fontsize: int = 72,
    banner_size: int = 44,
) -> Path:
    lines = [
        "[Script Info]",
        "ScriptType: v4.00+",
        f"PlayResX: {width}",
        f"PlayResY: {height}",
        "WrapStyle: 0",
        "ScaledBorderAndShadow: yes",
        "YCbCr Matrix: TV.709",
        "",
        "[V4+ Styles]",
        "Format: Name, Fontname, Fontsize, PrimaryColour, SecondaryColour, OutlineColour, "
        "BackColour, Bold, Italic, Underline, StrikeOut, ScaleX, ScaleY, Spacing, Angle, "
        "BorderStyle, Outline, Shadow, Alignment, MarginL, MarginR, MarginV, Encoding",
        f"Style: Sub,{font},{fontsize},&H00FFFFFF,&H000000FF,&H80000000,&H00000000,"
        f"-1,0,0,0,100,100,0,0,3,16,0,2,60,60,430,1",
        f"Style: Banner,{font},{banner_size},&H00FFFFFF,&H000000FF,&H99000000,&H00000000,"
        f"-1,0,0,0,100,100,1,0,3,12,0,8,60,60,120,1",
        "",
        "[Events]",
        "Format: Layer, Start, End, Style, Name, MarginL, MarginR, MarginV, Effect, Text",
    ]

    if banner:
        lines.append(f"Dialogue: 0,{_ts(0)},{_ts(total)},Banner,,0,0,0,,{_clean(banner)}")

    for c in chunks:
        text = _clean(c["text"]).upper()
        lines.append(
            f"Dialogue: 0,{_ts(c['start'])},{_ts(c['end'])},Sub,,0,0,0,,"
            f"{{\\fad(70,50)\\fscx108\\fscy108\\t(0,130,\\fscx100\\fscy100)}}{text}"
        )

    p = Path(out_path)
    p.write_text("\n".join(lines) + "\n", encoding="utf-8")
    return p
