#!/usr/bin/env python3
"""Image helper. Usage:
  img.py commons "query" [n]  -> Wikimedia Commons images: thumb (1000px url, hotlinkable), page, license, credit, w, h
  img.py wiki "Article title" -> lead image + all images used on that English Wikipedia article
  img.py check URL [URL...]   -> for each URL prints status + content-type (use to verify any image/link before citing)
"""
import json, sys, urllib.parse, urllib.request
UA = {"User-Agent": "research-helper/1.0 (generic client)"}

def get(url):
    req = urllib.request.Request(url, headers=UA)
    with urllib.request.urlopen(req, timeout=30) as r:
        return json.loads(r.read().decode())

def fmt(pages):
    res = []
    for p in pages:
        ii = (p.get("imageinfo") or [{}])[0]
        if not ii.get("url"):
            continue
        if not (ii.get("mime") or "").startswith("image/"):
            continue
        md = ii.get("extmetadata") or {}
        import re
        strip = lambda s: re.sub(r"<[^>]+>", "", s or "").strip()[:140]
        res.append({"title": p.get("title"), "thumb": ii.get("thumburl") or ii.get("url"),
                    "page": ii.get("descriptionurl"), "w": ii.get("width"), "h": ii.get("height"),
                    "license": strip((md.get("LicenseShortName") or {}).get("value")),
                    "credit": strip((md.get("Artist") or {}).get("value")),
                    "desc": strip((md.get("ImageDescription") or {}).get("value"))})
    return res

def commons(q, n=12):
    u = ("https://commons.wikimedia.org/w/api.php?action=query&format=json&generator=search&gsrnamespace=6"
         f"&gsrlimit={n}&gsrsearch={urllib.parse.quote(q)}&prop=imageinfo&iiprop=url|size|mime|extmetadata&iiurlwidth=1000")
    d = get(u)
    return fmt((d.get("query") or {}).get("pages", {}).values())

def wiki(title, n=30):
    u = ("https://en.wikipedia.org/w/api.php?action=query&format=json&redirects=1&generator=images"
         f"&gimlimit={n}&titles={urllib.parse.quote(title)}&prop=imageinfo&iiprop=url|size|mime|extmetadata&iiurlwidth=1000")
    d = get(u)
    return [x for x in fmt((d.get("query") or {}).get("pages", {}).values()) if (x["w"] or 0) >= 300]

def check(urls):
    for u in urls:
        try:
            req = urllib.request.Request(u, headers={"User-Agent": "Mozilla/5.0", "Range": "bytes=0-2048"})
            with urllib.request.urlopen(req, timeout=20) as r:
                print(r.status, r.headers.get("Content-Type"), u)
        except Exception as e:
            print("FAIL", str(e)[:80], u)

if __name__ == "__main__":
    c = sys.argv[1]
    if c == "commons":
        print(json.dumps(commons(sys.argv[2], int(sys.argv[3]) if len(sys.argv) > 3 else 12), ensure_ascii=False, indent=1))
    elif c == "wiki":
        print(json.dumps(wiki(sys.argv[2]), ensure_ascii=False, indent=1))
    elif c == "check":
        check(sys.argv[2:])
