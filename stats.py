from __future__ import annotations

from src.state import load_state, save_state


def refresh_stats(state: dict | None = None) -> dict:
    state = state if state is not None else load_state()
    posts = state.get("posts", [])
    ids = [p["video_id"] for p in posts if p.get("video_id")][-50:]
    if not ids:
        print("No uploaded videos yet — stats are empty.")
        return state

    from src.upload import service

    svc = service()
    resp = svc.videos().list(part="statistics", id=",".join(ids)).execute()
    by_id = {it["id"]: it.get("statistics", {}) for it in resp.get("items", [])}

    stats = {}
    for p in posts:
        st = by_id.get(p.get("video_id"))
        if st:
            stats[p["video_id"]] = {
                "views": int(st.get("viewCount", 0)),
                "likes": int(st.get("likeCount", 0)),
                "comments": int(st.get("commentCount", 0)),
                "joke_id": p.get("joke_id"),
                "title": p.get("title"),
            }
    state["stats"] = stats
    save_state(state)
    top = sorted(stats.items(), key=lambda kv: kv[1]["views"], reverse=True)[:3]
    for vid, s in top:
        print(f"{s['views']:>7} views — {s['title']}")
    return state


if __name__ == "__main__":
    refresh_stats()
