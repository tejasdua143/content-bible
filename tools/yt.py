#!/usr/bin/env python3
"""YouTube helper. Usage:
  yt.py search "query" [n]        -> JSON list: id,title,channel,views,duration,url (real, live videos)
  yt.py shorts "query" [n]        -> same, but searches for Shorts (vertical references)
  yt.py comments VIDEO_ID [n]     -> JSON list of top comments: author,text,likes
  yt.py info VIDEO_ID             -> title, channel, views, upload_date, duration, description[:600]
"""
import json, subprocess, sys

def run(args, timeout=120):
    p = subprocess.run(["yt-dlp", "--no-warnings", "--ignore-errors"] + args,
                       capture_output=True, text=True, timeout=timeout)
    return p.stdout

def search(q, n=10, shorts=False):
    if shorts:
        q = q + " #shorts"
    out = run(["--flat-playlist", "-J", f"ytsearch{n}:{q}"])
    try:
        d = json.loads(out)
    except Exception:
        return []
    res = []
    for e in d.get("entries") or []:
        if not e or not e.get("id"):
            continue
        res.append({"id": e["id"], "title": e.get("title"), "channel": e.get("channel") or e.get("uploader"),
                    "views": e.get("view_count"), "duration_s": e.get("duration"),
                    "url": f"https://www.youtube.com/watch?v={e['id']}"})
    return res

def comments(vid, n=40):
    cs = []
    for client in ("web_safari", "default", "tv", "mweb"):
        pc = "" if client == "default" else f"player_client={client};"
        out = run(["--ignore-no-formats-error", "--skip-download", "--write-comments", "--extractor-args",
                   f"youtube:{pc}max_comments={n},all,0,0;comment_sort=top", "-J",
                   f"https://www.youtube.com/watch?v={vid}"], timeout=300)
        try:
            cs = json.loads(out).get("comments") or []
        except Exception:
            cs = []
        if cs:
            break
    cs = sorted(cs, key=lambda c: c.get("like_count") or 0, reverse=True)[:n]
    return [{"author": c.get("author"), "text": c.get("text"), "likes": c.get("like_count")} for c in cs]

def info(vid):
    out = run(["--skip-download", "-J", f"https://www.youtube.com/watch?v={vid}"])
    try:
        d = json.loads(out)
    except Exception:
        return {"error": "not found"}
    return {"id": vid, "title": d.get("title"), "channel": d.get("channel"), "views": d.get("view_count"),
            "upload_date": d.get("upload_date"), "duration_s": d.get("duration"),
            "description": (d.get("description") or "")[:600]}

if __name__ == "__main__":
    cmd = sys.argv[1]
    if cmd in ("search", "shorts"):
        n = int(sys.argv[3]) if len(sys.argv) > 3 else 10
        print(json.dumps(search(sys.argv[2], n, cmd == "shorts"), ensure_ascii=False, indent=1))
    elif cmd == "comments":
        n = int(sys.argv[3]) if len(sys.argv) > 3 else 40
        print(json.dumps(comments(sys.argv[2], n), ensure_ascii=False, indent=1))
    elif cmd == "info":
        print(json.dumps(info(sys.argv[2]), ensure_ascii=False, indent=1))
