from __future__ import annotations

import argparse
import os
import traceback
from datetime import datetime, timedelta, timezone

from assemble import render
from config import ROOT, load_config
from script_gen import ScriptGen
from state import load_state, save_state


def next_slot(times_msk, taken=None, now_utc=None, min_lead_minutes: int = 10):
    taken = set(taken or ())
    now_utc = now_utc or datetime.now(timezone.utc)
    msk = timezone(timedelta(hours=3))
    local = now_utc.astimezone(msk)
    for d in range(0, 6):
        for t in sorted(times_msk):
            h, m = map(int, t.split(":"))
            cand = (local + timedelta(days=d)).replace(hour=h, minute=m, second=0, microsecond=0)
            if cand < local + timedelta(minutes=min_lead_minutes):
                continue
            stamp = cand.astimezone(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
            if stamp in taken:
                continue
            return cand.astimezone(timezone.utc)
    raise RuntimeError("Could not pick a publish slot")


def build_description(script: dict) -> str:
    tag = script.get("tag") or "Gaming funnies"
    return (
        f"{tag} 🎮\n\n"
        f"A full minute of gaming laughs to brighten your break.\n\n"
        f"New one every day — swing by tomorrow.\n\n"
        f"#shorts #gta6 #gaming #funny #gamer #gaminghumor\n\n"
        f"Voice and editing made automatically (AI)."
    )


def build_tags(script: dict) -> list[str]:
    tags = [
        "gaming", "funny", "gaming funnies", "gaming humor", "gamer", "funny shorts", "shorts",
        "relatable gaming", "gta6", "gta 6", "viral shorts", "best shorts", "daily shorts",
        "funny clips", "trending shorts", "random videos", "30 second videos", "entertainment shorts",
        "wow clips", "satisfying clips", "cool videos", "gaming shorts", "gta 6 clips", "cars",
        "supercars", "dreamcar", "luxury cars", "car edits", "hypercars", "jdm", "carspotting",
        "shorts feed", "shorts channel", "best of internet", "grand theft auto 6",
    ]
    if script.get("tag"):
        tags.append(script["tag"].lower())
    return tags


def notify(text: str) -> None:
    tok = os.environ.get("TG_BOT_TOKEN")
    chat = os.environ.get("TG_CHAT_ID")
    if not tok or not chat:
        return
    try:
        import requests

        requests.post(
            f"https://api.telegram.org/bot{tok}/sendMessage",
            json={"chat_id": chat, "text": text, "disable_web_page_preview": True},
            timeout=20,
        )
    except Exception as exc:
        print(f"[telegram] {exc}")


def run(args) -> None:
    cfg = load_config(args.config)
    state = load_state()
    gen = ScriptGen(cfg, state)

    uploaded = []
    for i in range(args.count):
        script = gen.generate()
        stamp = datetime.now(timezone.utc).strftime("%Y%m%d-%H%M%S")
        suffix = "" if i == 0 else f"-{i}"
        out_dir = ROOT / "out" / f"{stamp}_{script['joke_id']}{suffix}"

        print(f"[{i + 1}/{args.count}] {script['joke_id']}: {script['title']}")
        meta = render(script, cfg, out_dir)
        gen.commit(script["joke_id"])
        print(f"   rendered: {meta['duration']} s, words: {meta['words']}, captions: {meta['chunks']}")

        if args.dry_run or args.no_upload:
            print(f"   dry-run -> {out_dir / 'video.mp4'}")
            save_state(state)
            continue

        from upload import upload_video

        taken = {p.get("publish_at") for p in state.get("posts", []) if p.get("publish_at")}
        slot = next_slot(cfg["publish"]["times_msk"], taken)
        publish_at = slot.strftime("%Y-%m-%dT%H:%M:%SZ")
        video_id = upload_video(
            out_dir / "video.mp4",
            script["title"] + " #gta6",
            build_description(script),
            tags=build_tags(script),
            publish_at=publish_at,
            category_id=str(cfg["publish"].get("category_id", "20")),
        )
        state.setdefault("posts", []).append(
            {
                "joke_id": script["joke_id"],
                "title": script["title"],
                "video_id": video_id,
                "publish_at": publish_at,
                "created_at": datetime.now(timezone.utc).isoformat(timespec="seconds"),
                "duration": meta["duration"],
            }
        )
        save_state(state)
        uploaded.append((script["title"], video_id, publish_at))
        print(f"   uploaded: https://youtu.be/{video_id} (publishes {publish_at})")

    if uploaded:
        lines = [f"🎬 Done: {t}\nhttps://youtu.be/{v}\nGoes live: {p}" for t, v, p in uploaded]
        notify("\n\n".join(lines))


def main() -> None:
    ap = argparse.ArgumentParser(description="YouTube Shorts pipeline: Gaming Funnies")
    ap.add_argument("--count", type=int, default=1)
    ap.add_argument("--config", default=None)
    ap.add_argument("--dry-run", action="store_true")
    ap.add_argument("--no-upload", action="store_true")
    args = ap.parse_args()

    try:
        run(args)
    except Exception as exc:
        traceback.print_exc()
        notify(f"❌ Pipeline failed: {exc}")
        raise SystemExit(1)


if __name__ == "__main__":
    main()
