#!/usr/bin/env python3
"""Build index.html: a self-contained viewer for the content bible library.

Reads ideas.json and every data/<id>.json that parses. Writes one index.html with
all CSS/JS inline. Bibles are embedded one per <script type="application/json">
tag and parsed on demand. Python 3.9, stdlib only.
"""
import json
import os
import re
import sys

ROOT = os.path.dirname(os.path.abspath(__file__))
SAFE_ID = re.compile(r"^[A-Za-z0-9_-]+$")


def warn(msg):
    print("warning: " + msg, file=sys.stderr)


def as_list(v):
    if v is None or v == "":
        return []
    if isinstance(v, list):
        return v
    if isinstance(v, dict):
        vals = list(v.values())
        if vals and all(isinstance(x, (dict, list)) for x in vals):
            return vals
        return [v]
    return [v]


def as_dict(v):
    return v if isinstance(v, dict) else {}


def text(v):
    if v is None:
        return ""
    if isinstance(v, str):
        return v.strip()
    if isinstance(v, (int, float, bool)):
        return str(v)
    if isinstance(v, list):
        return ", ".join(t for t in (text(x) for x in v) if t)
    if isinstance(v, dict):
        for k in ("text", "name", "title", "value", "verdict", "line"):
            if k in v:
                return text(v[k])
        return " ".join(text(x) for x in v.values())
    return ""


def summarize(idea, bible):
    """Small record for the home grid, so the home view never parses a bible."""
    s = {"id": idea["id"], "tab": idea["tab"], "title": idea["title"], "ready": bible is not None}
    if bible is None:
        return s
    pc = bible.get("premise_check")
    verdict = text(as_dict(pc).get("verdict")) if isinstance(pc, dict) else text(pc)
    at = as_dict(bible.get("audience_talk"))
    quotes = 0
    for th in as_list(at.get("themes")):
        if isinstance(th, dict):
            quotes += len(as_list(th.get("quotes")))
    vis = as_dict(bible.get("visuals"))
    images = [x for x in as_list(vis.get("images")) if isinstance(x, dict) and text(x.get("url")).startswith("http")]
    videos = [x for x in as_list(bible.get("videos")) if isinstance(x, dict) and SAFE_ID.match(text(x.get("id")) or "-!")]
    cover = None
    if videos:
        cover = "https://i.ytimg.com/vi/%s/hqdefault.jpg" % text(videos[0].get("id"))
    elif images:
        cover = text(images[0].get("url"))
    people = []
    for p in as_list(bible.get("people")):
        n = text(p.get("name")) if isinstance(p, dict) else text(p)
        if n:
            people.append(n)
    s.update({
        "one_liner": text(bible.get("one_liner")),
        "verdict": verdict,
        "cover": cover,
        "people": people,
        "counts": {
            "lenses": len(as_list(bible.get("lenses"))),
            "videos": len(as_list(bible.get("videos"))),
            "images": len(images),
            "quotes": quotes,
        },
    })
    return s


def embed(obj):
    # JSON inside <script>: escaping "<" makes "</script>" and "<!--" impossible.
    return (json.dumps(obj, ensure_ascii=False)
            .replace("<", "\\u003c")
            .replace(" ", "\\u2028")
            .replace(" ", "\\u2029"))


def main():
    with open(os.path.join(ROOT, "ideas.json"), encoding="utf-8") as f:
        ideas = json.load(f)
    ideas = [i for i in ideas if isinstance(i, dict) and SAFE_ID.match(str(i.get("id", "")))]
    known = {i["id"] for i in ideas}

    bibles = {}
    data_dir = os.path.join(ROOT, "data")
    for name in sorted(os.listdir(data_dir)) if os.path.isdir(data_dir) else []:
        if not name.endswith(".json"):
            continue
        bid = name[:-5]
        path = os.path.join(data_dir, name)
        try:
            with open(path, encoding="utf-8") as f:
                d = json.load(f)
        except Exception as e:  # malformed or half-written file
            warn("skipping %s (%s)" % (name, e))
            continue
        if not isinstance(d, dict):
            warn("skipping %s (top level is not an object)" % name)
            continue
        if bid not in known:
            warn("skipping %s (id not in ideas.json)" % name)
            continue
        bibles[bid] = d

    drafts_dir = os.path.join(ROOT, "drafts")
    n_drafts = 0
    for bid in list(bibles):
        dp = os.path.join(drafts_dir, bid + ".json")
        if os.path.isfile(dp):
            try:
                with open(dp, encoding="utf-8") as f:
                    dr = json.load(f)
                if isinstance(dr, dict):
                    bibles[bid]["draft_script"] = dr
                    n_drafts += 1
            except Exception as e:
                warn("skipping draft %s (%s)" % (bid, e))
    print("Drafts merged: %d" % n_drafts)

    summary = []
    for idea in ideas:
        try:
            summary.append(summarize(idea, bibles.get(idea["id"])))
        except Exception as e:
            warn("summary failed for %s (%s); marking as researching" % (idea["id"], e))
            bibles.pop(idea["id"], None)
            summary.append({"id": idea["id"], "tab": idea["tab"], "title": idea["title"], "ready": False})

    tags = []
    for bid, d in bibles.items():
        tags.append('<script type="application/json" id="bible-%s">%s</script>' % (bid, embed(d)))

    html = (TEMPLATE
            .replace("/*__CSS__*/", CSS)
            .replace("/*__JS__*/", JS)
            .replace("__SUMMARY__", embed(summary))
            .replace("<!--__BIBLES__-->", "\n".join(tags)))
    out = os.path.join(ROOT, "index.html")
    with open(out, "w", encoding="utf-8") as f:
        f.write(html)
    print("Built index.html: %d of %d ideas ready (%.1f MB)" % (len(bibles), len(ideas), len(html.encode("utf-8")) / 1e6))


TEMPLATE = r"""<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="robots" content="noindex, nofollow">
<meta name="viewport" content="width=device-width, initial-scale=1, viewport-fit=cover">
<title>Content Bible</title>
<link rel="icon" href="data:image/svg+xml,%3Csvg xmlns=%27http://www.w3.org/2000/svg%27 viewBox=%270 0 32 32%27%3E%3Crect width=%2732%27 height=%2732%27 rx=%277%27 fill=%27%231b1a17%27/%3E%3Ctext x=%2716%27 y=%2723%27 font-family=%27Georgia%27 font-size=%2720%27 fill=%27%23fff%27 text-anchor=%27middle%27%3EB%3C/text%3E%3C/svg%3E">
<link rel="preconnect" href="https://fonts.googleapis.com">
<link rel="preconnect" href="https://fonts.gstatic.com" crossorigin>
<link href="https://fonts.googleapis.com/css2?family=Inter:wght@400;500;600;700&family=Newsreader:ital,opsz,wght@0,6..72,400;0,6..72,500;0,6..72,600;1,6..72,400&display=swap" rel="stylesheet">
<style>/*__CSS__*/</style>
</head>
<body>
<div id="home" class="view"></div>
<div id="idea" class="view" hidden></div>
<div id="lb" class="lb" hidden role="dialog" aria-modal="true"></div>
<div id="toast" class="toast" role="status" aria-live="polite"></div>
<script type="application/json" id="summary">__SUMMARY__</script>
<!--__BIBLES__-->
<script>/*__JS__*/</script>
</body>
</html>
"""

CSS = r"""
:root{
  --bg:#f7f5f0; --surface:#ffffff; --surface2:#efece5; --ink:#1b1a17; --ink2:#55524b; --ink3:#8a867c;
  --line:#e3dfd6; --shadow:0 1px 2px rgba(0,0,0,.04),0 4px 16px rgba(0,0,0,.05);
  --serif:"Newsreader",Georgia,"Times New Roman",serif;
  --sans:"Inter",-apple-system,BlinkMacSystemFont,"Segoe UI",system-ui,sans-serif;
  --mono:ui-monospace,"SF Mono",Menlo,Consolas,monospace;
  --accent:#2f4fd8; --accent-soft:rgba(47,79,216,.09);
  --ok:#1f7a4a; --ok-bg:#e3f3e9; --mid:#9a6400; --mid-bg:#fbefd6; --bad:#b4361f; --bad-bg:#fbe4de; --old:#5e5a52; --old-bg:#ebe8e1;
  --r:14px;
}
@media (prefers-color-scheme: dark){
  :root{
    --bg:#121210; --surface:#1b1a17; --surface2:#24231f; --ink:#eceae4; --ink2:#b3afa5; --ink3:#7f7b72;
    --line:#2e2c27; --shadow:0 1px 2px rgba(0,0,0,.3);
    --ok:#6fd39c; --ok-bg:#183626; --mid:#f0bf62; --mid-bg:#3a2d12; --bad:#ff8f78; --bad-bg:#401d16; --old:#bdb8ad; --old-bg:#2c2a25;
  }
}
.t-info{--accent:#3557e0; --accent-soft:rgba(53,87,224,.10)}
.t-rcb{--accent:#c8102e; --accent-soft:rgba(200,16,46,.09)}
.t-cric{--accent:#1b7f4c; --accent-soft:rgba(27,127,76,.10)}
@media (prefers-color-scheme: dark){
  .t-info{--accent:#8ea4ff; --accent-soft:rgba(142,164,255,.12)}
  .t-rcb{--accent:#ff6b7d; --accent-soft:rgba(255,107,125,.12)}
  .t-cric{--accent:#5fd49a; --accent-soft:rgba(95,212,154,.12)}
}
*{box-sizing:border-box}
html{-webkit-text-size-adjust:100%}
body{margin:0;background:var(--bg);color:var(--ink);font:16px/1.6 var(--sans);-webkit-font-smoothing:antialiased}
body.lock{overflow:hidden}
a{color:inherit}
button{font:inherit;color:inherit;background:none;border:0;padding:0;cursor:pointer}
img{display:block;max-width:100%}
[hidden]{display:none!important}
.wrap{max-width:1100px;margin:0 auto;padding:0 20px}
.muted{color:var(--ink2)}
.small{font-size:13px}
.serif{font-family:var(--serif)}
:focus-visible{outline:2px solid var(--accent);outline-offset:2px;border-radius:6px}

/* ---------- home ---------- */
.mast{padding:48px 0 20px}
.mast h1{font:500 clamp(44px,8vw,76px)/1 var(--serif);letter-spacing:-.02em;margin:0}
.mast p{margin:12px 0 0;color:var(--ink2);font-size:15px}
.mast .count b{color:var(--ink);font-weight:600}
.controls{position:sticky;top:0;z-index:20;background:color-mix(in srgb,var(--bg) 88%,transparent);backdrop-filter:blur(12px);-webkit-backdrop-filter:blur(12px);border-bottom:1px solid var(--line);padding:12px 0}
.controls .wrap{display:flex;gap:10px;flex-wrap:wrap;align-items:center}
.search{flex:1 1 260px;min-width:0;position:relative}
.search input{width:100%;font:inherit;font-size:15px;padding:10px 14px 10px 38px;border-radius:999px;border:1px solid var(--line);background:var(--surface);color:var(--ink)}
.search input:focus{outline:none;border-color:var(--ink3)}
.search svg{position:absolute;left:13px;top:50%;transform:translateY(-50%);color:var(--ink3)}
.search kbd{position:absolute;right:12px;top:50%;transform:translateY(-50%);font:11px var(--mono);color:var(--ink3);border:1px solid var(--line);border-radius:5px;padding:1px 6px}
.seg{display:flex;background:var(--surface2);border-radius:999px;padding:3px;gap:2px;overflow-x:auto;scrollbar-width:none;max-width:100%}
.seg::-webkit-scrollbar{display:none}
.seg button{white-space:nowrap;font-size:13.5px;font-weight:500;padding:7px 13px;border-radius:999px;color:var(--ink2)}
.seg button[aria-pressed=true]{background:var(--surface);color:var(--ink);box-shadow:var(--shadow)}
.starfilter{display:inline-flex;align-items:center;gap:6px;font-size:13.5px;font-weight:500;padding:8px 13px;border-radius:999px;border:1px solid var(--line);color:var(--ink2);white-space:nowrap}
.starfilter[aria-pressed=true]{background:var(--ink);color:var(--bg);border-color:var(--ink)}
.group{padding:36px 0 8px}
.group-h{display:flex;align-items:baseline;gap:12px;margin:0 0 18px;padding-bottom:10px;border-bottom:2px solid var(--accent)}
.group-h h2{font:500 30px/1.1 var(--serif);margin:0;letter-spacing:-.01em}
.group-h span{color:var(--ink3);font-size:13px}
.grid{display:grid;grid-template-columns:repeat(auto-fill,minmax(300px,1fr));gap:20px}
.card{position:relative;background:var(--surface);border-radius:var(--r);overflow:hidden;box-shadow:var(--shadow);border:1px solid var(--line);display:flex;flex-direction:column;transition:transform .2s ease,box-shadow .2s ease}
.card:hover{transform:translateY(-2px);box-shadow:0 2px 4px rgba(0,0,0,.05),0 12px 28px rgba(0,0,0,.09)}
.cover{aspect-ratio:16/9;background:var(--accent-soft);position:relative;overflow:hidden}
.cover img{width:100%;height:100%;object-fit:cover}
.cover .ph{position:absolute;inset:0;display:grid;place-items:center;font:500 54px var(--serif);color:var(--accent);opacity:.5}
.card-b{padding:16px 18px 18px;display:flex;flex-direction:column;gap:9px;flex:1}
.card h3{font:500 21px/1.22 var(--serif);margin:0;letter-spacing:-.005em}
.card h3 a{text-decoration:none}
.card h3 a::after{content:"";position:absolute;inset:0;z-index:1}
.card .ol{font-size:14px;line-height:1.5;color:var(--ink2);margin:0;display:-webkit-box;-webkit-line-clamp:3;-webkit-box-orient:vertical;overflow:hidden}
.card .meta{margin-top:auto;padding-top:6px;display:flex;align-items:center;gap:10px;flex-wrap:wrap;font-size:12px;color:var(--ink3)}
.star{position:absolute;top:10px;right:10px;z-index:2;width:36px;height:36px;border-radius:50%;display:grid;place-items:center;background:rgba(0,0,0,.45);color:#fff;backdrop-filter:blur(6px)}
.star svg{width:18px;height:18px}
.star[aria-pressed=true]{background:#f5b301;color:#1b1a17}
.card.off{box-shadow:none;background:transparent;border-style:dashed}
.card.off:hover{transform:none}
.card.off .card-b{padding:18px}
.card.off h3{color:var(--ink2)}
.pulse{display:inline-flex;align-items:center;gap:7px;font-size:12px;font-weight:500;color:var(--ink3);text-transform:uppercase;letter-spacing:.06em}
.pulse::before{content:"";width:7px;height:7px;border-radius:50%;background:var(--accent);opacity:.6;animation:pulse 1.6s ease-in-out infinite}
@keyframes pulse{50%{opacity:.15}}
@media (prefers-reduced-motion: reduce){.pulse::before{animation:none}.card{transition:none}}
.empty{padding:60px 0;text-align:center;color:var(--ink2)}
.foot{padding:48px 0 64px;color:var(--ink3);font-size:13px}

/* badges & chips */
.badge{display:inline-flex;align-items:center;gap:6px;font-size:12px;font-weight:600;padding:3px 10px;border-radius:999px;white-space:nowrap;letter-spacing:.01em}
.badge::before{content:"";width:6px;height:6px;border-radius:50%;background:currentColor}
.v-holds{color:var(--ok);background:var(--ok-bg)}
.v-partly{color:var(--mid);background:var(--mid-bg)}
.v-shaky{color:var(--bad);background:var(--bad-bg)}
.v-outdated{color:var(--old);background:var(--old-bg)}
.v-other{color:var(--ink2);background:var(--surface2)}
.chip{display:inline-flex;align-items:center;gap:6px;font-size:12.5px;font-weight:500;padding:4px 11px;border-radius:999px;background:var(--surface2);color:var(--ink2);white-space:nowrap;text-decoration:none}
.chip.acc{background:var(--accent-soft);color:var(--accent)}
button.chip[aria-pressed=true]{background:var(--ink);color:var(--bg)}
a.chip:hover,button.chip:hover{color:var(--ink)}
.chips{display:flex;flex-wrap:wrap;gap:8px}

/* ---------- idea ---------- */
.bar{position:sticky;top:0;z-index:30;background:color-mix(in srgb,var(--bg) 90%,transparent);backdrop-filter:blur(12px);-webkit-backdrop-filter:blur(12px);border-bottom:1px solid var(--line)}
.bar .wrap{display:flex;align-items:center;gap:6px;height:52px}
.back{flex:none;display:inline-flex;align-items:center;gap:6px;font-size:14px;font-weight:500;padding:7px 12px 7px 8px;border-radius:999px;color:var(--ink2)}
.back:hover{background:var(--surface2);color:var(--ink)}
.navs{flex:1;min-width:0;display:flex;gap:2px;overflow-x:auto;scrollbar-width:none;scroll-behavior:smooth;mask-image:linear-gradient(90deg,transparent 0,#000 12px,#000 calc(100% - 24px),transparent)}
.navs::-webkit-scrollbar{display:none}
.navs button{flex:none;font-size:13.5px;font-weight:500;padding:7px 11px;border-radius:999px;color:var(--ink3)}
.navs button:hover{color:var(--ink)}
.navs button.on{color:var(--accent);background:var(--accent-soft)}
.hero{padding:44px 0 28px}
.kicker{font-size:12.5px;font-weight:600;letter-spacing:.1em;text-transform:uppercase;color:var(--accent)}
.hero h1{font:500 clamp(34px,5.6vw,58px)/1.06 var(--serif);letter-spacing:-.02em;margin:12px 0 0;max-width:900px;text-wrap:balance}
.hero .lede{font:400 clamp(19px,2.3vw,23px)/1.45 var(--serif);color:var(--ink2);margin:18px 0 0;max-width:46em}
.premise{margin-top:26px;border-radius:var(--r);padding:18px 20px;background:var(--surface);border:1px solid var(--line);max-width:860px}
.premise .h{display:flex;align-items:center;gap:10px;font-size:12.5px;font-weight:600;letter-spacing:.06em;text-transform:uppercase;color:var(--ink3);margin-bottom:8px}
.premise p{margin:0;font-size:15.5px;line-height:1.65}
.stats{display:flex;flex-wrap:wrap;gap:8px 22px;margin-top:22px;font-size:13.5px;color:var(--ink3)}
.stats b{color:var(--ink);font-weight:600;font-size:15px;margin-right:4px}
.sec{padding:40px 0 8px;scroll-margin-top:64px}
.sec>h2{display:flex;align-items:baseline;gap:10px;font:500 32px/1.1 var(--serif);letter-spacing:-.01em;margin:0 0 22px;padding-top:24px;border-top:1px solid var(--line)}
.sec>h2 small{font:500 13px var(--sans);color:var(--ink3)}
h3.sub{font:600 12.5px var(--sans);letter-spacing:.08em;text-transform:uppercase;color:var(--ink3);margin:32px 0 14px}
.prose{font:400 19px/1.72 var(--serif);max-width:42em}
.prose p{margin:0 0 1.05em}
.prose p:first-child::first-letter{font-size:3.3em;float:left;line-height:.86;padding:6px 10px 0 0;color:var(--accent);font-weight:500}
.para{max-width:44em;font-size:16px;line-height:1.7;margin:0 0 14px}
.src{font-size:12.5px;color:var(--ink3);text-decoration:none;border-bottom:1px solid var(--line)}
a.src:hover{color:var(--accent);border-color:var(--accent)}

.facts{list-style:none;margin:0;padding:0;counter-reset:f;max-width:860px}
.facts li{counter-increment:f;position:relative;padding:14px 0 14px 46px;border-bottom:1px solid var(--line)}
.facts li::before{content:counter(f,decimal-leading-zero);position:absolute;left:0;top:16px;font:500 13px var(--mono);color:var(--ink3)}
.facts .t{font-size:16px;line-height:1.55}
.facts .m{margin-top:5px;display:flex;gap:10px;flex-wrap:wrap;align-items:center}

.tiles{display:grid;grid-template-columns:repeat(auto-fill,minmax(240px,1fr));gap:14px}
.tile{background:var(--surface);border:1px solid var(--line);border-radius:var(--r);padding:20px;display:flex;flex-direction:column;gap:6px}
.tile .v{font:500 clamp(30px,4vw,40px)/1.05 var(--serif);color:var(--accent);letter-spacing:-.01em;overflow-wrap:anywhere}
.tile .l{font-weight:600;font-size:14.5px;line-height:1.4}
.tile .c{font-size:13.5px;line-height:1.5;color:var(--ink2)}
.tile .src{margin-top:auto;padding-top:6px;align-self:flex-start}

.tl{list-style:none;margin:0;padding:0 0 0 4px;max-width:820px}
.tl li{position:relative;padding:0 0 22px 30px;border-left:2px solid var(--line)}
.tl li:last-child{border-color:transparent}
.tl li::before{content:"";position:absolute;left:-7px;top:6px;width:12px;height:12px;border-radius:50%;background:var(--bg);border:2px solid var(--accent)}
.tl .d{font:600 13px var(--sans);color:var(--accent);letter-spacing:.02em}
.tl .e{font-size:16px;line-height:1.55;margin-top:2px}

.people{display:grid;grid-template-columns:repeat(auto-fill,minmax(250px,1fr));gap:12px}
.person{background:var(--surface);border:1px solid var(--line);border-radius:12px;padding:16px}
.person .n{font:500 19px/1.2 var(--serif)}
.person .r{font-size:13px;color:var(--accent);font-weight:500;margin-top:3px}
.person .w{font-size:14px;line-height:1.5;color:var(--ink2);margin-top:8px}

.callout{background:var(--accent-soft);border-radius:var(--r);padding:18px 20px;max-width:860px}
.callout .h{font-size:12px;font-weight:700;letter-spacing:.08em;text-transform:uppercase;color:var(--accent);margin-bottom:6px}
.callout p{margin:0;font-size:15.5px;line-height:1.6}
.theme{padding:22px 0;border-top:1px solid var(--line)}
.theme:first-of-type{border-top:0}
.theme .th{display:flex;gap:10px;align-items:center;flex-wrap:wrap}
.theme .th h4{font:500 22px/1.25 var(--serif);margin:0}
.theme .say{margin:8px 0 14px;color:var(--ink2);max-width:46em;font-size:15.5px}
.sh-dominant{background:var(--accent);color:var(--bg)}
.sh-common{background:var(--accent-soft);color:var(--accent)}
.quotes{display:grid;grid-template-columns:repeat(auto-fill,minmax(260px,1fr));gap:12px}
.quote{background:var(--surface);border:1px solid var(--line);border-radius:12px;padding:16px 16px 12px;display:flex;flex-direction:column;gap:10px}
.quote .q{font:400 17px/1.45 var(--serif);overflow-wrap:anywhere}
.quote .q::before{content:"\201C";color:var(--accent);font-size:1.4em;line-height:0;vertical-align:-.3em;margin-right:2px}
.quote .f{margin-top:auto;display:flex;gap:10px;align-items:center;font-size:12px;color:var(--ink3);flex-wrap:wrap}
.qs{margin:0;padding-left:22px;max-width:820px}
.qs li{padding:6px 0;font-size:16px;line-height:1.5}
.qs li::marker{color:var(--accent);font-weight:600}

.pull{font:400 clamp(21px,2.6vw,26px)/1.4 var(--serif);border-left:3px solid var(--accent);padding:2px 0 2px 20px;max-width:40em;margin:0}
.cards{display:grid;grid-template-columns:repeat(auto-fill,minmax(270px,1fr));gap:12px}
.box{background:var(--surface);border:1px solid var(--line);border-radius:12px;padding:16px 18px}
.box .n{font:500 19px/1.25 var(--serif)}
.box .b{font-size:14.5px;line-height:1.55;margin-top:6px}
.box .w{font-size:13px;color:var(--ink3);margin-top:8px;line-height:1.5}
.myths{display:grid;gap:12px;max-width:900px}
.myth{display:grid;grid-template-columns:1fr 1fr;border:1px solid var(--line);border-radius:12px;overflow:hidden;background:var(--surface)}
.myth>div{padding:14px 16px;font-size:15px;line-height:1.5}
.myth .my{background:var(--surface2);color:var(--ink2)}
.myth .lab{display:block;font-size:11px;font-weight:700;letter-spacing:.1em;text-transform:uppercase;margin-bottom:4px}
.myth .my .lab{color:var(--bad)}
.myth .re .lab{color:var(--ok)}
.myth .src{display:inline-block;margin-top:6px}
.nobody{background:var(--ink);color:var(--bg);border-radius:var(--r);padding:22px 24px}
.nobody .h{font-size:12px;font-weight:700;letter-spacing:.1em;text-transform:uppercase;opacity:.7;margin-bottom:10px}
.nobody ol{margin:0;padding-left:22px}
.nobody li{padding:7px 0;font:400 18px/1.5 var(--serif)}

.lenses{display:grid;grid-template-columns:repeat(auto-fill,minmax(min(100%,460px),1fr));gap:16px}
.lens{background:var(--surface);border:1px solid var(--line);border-radius:var(--r);padding:20px 22px;display:flex;flex-direction:column;gap:12px}
.lens .top{display:flex;gap:10px;align-items:center;justify-content:space-between}
.lens .nm{font-size:12.5px;font-weight:700;letter-spacing:.08em;text-transform:uppercase;color:var(--accent)}
.lens .idx{font:500 12px var(--mono);color:var(--ink3)}
.lens .hook{font:500 25px/1.25 var(--serif);letter-spacing:-.01em;margin:0}
.lens .angle{font-size:15px;line-height:1.55;color:var(--ink2);margin:0}
.lens ol{margin:0;padding-left:20px;font-size:14px;line-height:1.5}
.lens ol li{padding:2px 0}
.lens .kv{display:grid;grid-template-columns:auto 1fr;gap:6px 12px;font-size:13.5px;line-height:1.5;border-top:1px solid var(--line);padding-top:12px}
.lens .kv dt{color:var(--ink3);font-weight:500}
.lens .kv dd{margin:0}

.hookgrp{margin-bottom:22px}
.hooks{display:grid;gap:8px;max-width:860px}
.hook-row{display:flex;align-items:center;gap:14px;text-align:left;width:100%;background:var(--surface);border:1px solid var(--line);border-radius:12px;padding:13px 16px;font:400 18px/1.4 var(--serif);transition:border-color .15s}
.hook-row:hover{border-color:var(--accent)}
.hook-row span{flex:1}
.hook-row em{font:500 12px var(--sans);font-style:normal;color:var(--ink3);flex:none}
.hook-row.done em{color:var(--ok)}

.script{margin-bottom:28px}
.script .sh{display:flex;align-items:center;gap:10px;flex-wrap:wrap;margin-bottom:12px}
.script .sh h4{font:500 22px/1.2 var(--serif);margin:0}
.btn{display:inline-flex;align-items:center;gap:6px;font-size:13px;font-weight:600;padding:7px 13px;border-radius:999px;border:1px solid var(--line);background:var(--surface);color:var(--ink);text-decoration:none;white-space:nowrap}
.btn:hover{border-color:var(--ink3)}
.btn.sm{padding:4px 10px;font-size:12px}
.beats{width:100%;border-collapse:collapse;background:var(--surface);border:1px solid var(--line);border-radius:12px;overflow:hidden;font-size:14.5px;line-height:1.5}
.beats th{text-align:left;font-size:11.5px;font-weight:700;letter-spacing:.08em;text-transform:uppercase;color:var(--ink3);padding:10px 14px;background:var(--surface2)}
.beats td{padding:12px 14px;border-top:1px solid var(--line);vertical-align:top}
.beats td.t{font:500 12.5px var(--mono);color:var(--accent);white-space:nowrap}
.beats td.vo{font:400 17px/1.45 var(--serif);width:38%}
.beats td.vi{color:var(--ink2);width:32%}
.beats td.ov{font-weight:600}

.gallery{columns:4 220px;column-gap:12px}
.ph-tile{break-inside:avoid;margin:0 0 12px;background:var(--surface);border:1px solid var(--line);border-radius:12px;overflow:hidden}
.ph-tile button{display:block;width:100%;background:var(--surface2)}
.ph-tile img{width:100%;height:auto;min-height:80px}
.ph-tile figcaption{padding:10px 12px 12px;font-size:13px;line-height:1.45}
.ph-tile .use{color:var(--accent);font-weight:500;font-size:12px;margin-top:4px}
.ph-tile .cr{color:var(--ink3);font-size:11.5px;margin-top:4px;overflow-wrap:anywhere}
.bleed{position:relative;left:50%;transform:translateX(-50%);width:min(1320px,calc(100vw - 40px))}
.list2{display:grid;gap:0;max-width:900px}
.list2>div{display:grid;grid-template-columns:1fr auto;gap:4px 16px;padding:12px 0;border-bottom:1px solid var(--line)}
.list2 .a{font-size:15.5px;line-height:1.5}
.list2 .b{font-size:13.5px;color:var(--ink2);grid-column:1/-1;line-height:1.5}
.gfx{display:grid;grid-template-columns:repeat(auto-fill,minmax(280px,1fr));gap:12px}
.gfx .box .b{font:13px/1.55 var(--mono);color:var(--ink2)}
.prompts{display:grid;gap:10px;max-width:900px}
.prompt{display:flex;gap:12px;align-items:flex-start;background:var(--surface);border:1px solid var(--line);border-radius:12px;padding:14px 16px;font-size:14.5px;line-height:1.55}
.prompt span{flex:1;overflow-wrap:anywhere}

.vfilters{margin-bottom:18px}
.videos{display:grid;grid-template-columns:repeat(auto-fill,minmax(250px,1fr));gap:18px}
.vid{display:flex;flex-direction:column;gap:8px;text-align:left}
.vid .th{position:relative;aspect-ratio:16/9;border-radius:10px;overflow:hidden;background:var(--surface2)}
.vid .th img{width:100%;height:100%;object-fit:cover;transition:transform .3s ease}
.vid:hover .th img{transform:scale(1.03)}
.vid .du{position:absolute;right:8px;bottom:8px;background:rgba(0,0,0,.78);color:#fff;font:600 11.5px var(--mono);padding:2px 6px;border-radius:5px}
.vid .play{position:absolute;inset:0;display:grid;place-items:center;opacity:0;transition:opacity .2s;background:rgba(0,0,0,.25)}
.vid:hover .play{opacity:1}
.vid .play span{width:48px;height:48px;border-radius:50%;background:rgba(255,255,255,.92);display:grid;place-items:center;color:#111}
.vid .tt{font-weight:600;font-size:14.5px;line-height:1.35;display:-webkit-box;-webkit-line-clamp:2;-webkit-box-orient:vertical;overflow:hidden}
.vid .ch{font-size:12.5px;color:var(--ink3)}
.vid .why{font-size:13.5px;line-height:1.5;color:var(--ink2)}
.vid .mo{font-size:12.5px;color:var(--accent);font-weight:500}

.cap{display:flex;gap:12px;align-items:flex-start;padding:12px 0;border-bottom:1px solid var(--line);max-width:860px}
.cap span{flex:1;font-size:16px;line-height:1.5}
.risk{display:grid;grid-template-columns:1fr 1fr;gap:0;border:1px solid var(--line);border-radius:12px;overflow:hidden;background:var(--surface);margin-bottom:10px;max-width:960px}
.risk>div{padding:14px 16px;font-size:14.5px;line-height:1.5}
.risk .rk{background:var(--bad-bg)}
.risk .lab{display:block;font-size:11px;font-weight:700;letter-spacing:.1em;text-transform:uppercase;margin-bottom:4px;color:var(--ink3)}
.risk .rk .lab{color:var(--bad)}
.sources{margin:0;padding-left:24px;max-width:900px}
.sources li{padding:6px 0;font-size:15px;line-height:1.45}
.sources li::marker{color:var(--ink3);font-size:13px}
.sources a{text-decoration:none;border-bottom:1px solid var(--line)}
.sources a:hover{border-color:var(--accent);color:var(--accent)}
.sources .p{color:var(--ink3);font-size:13px;margin-left:6px}
.gaps{margin:0;padding-left:22px;max-width:860px}
.gaps li{padding:6px 0;font-size:15px;line-height:1.55;color:var(--ink2)}

.pn{display:grid;grid-template-columns:1fr 1fr;gap:14px;padding:56px 0 72px}
.pn a{display:block;text-decoration:none;background:var(--surface);border:1px solid var(--line);border-radius:var(--r);padding:18px 20px}
.pn a:hover{border-color:var(--accent)}
.pn .l{font-size:12px;font-weight:600;letter-spacing:.08em;text-transform:uppercase;color:var(--ink3)}
.pn .t{font:500 19px/1.3 var(--serif);margin-top:6px}
.pn .nx{text-align:right;grid-column:2}

/* lightbox */
.lb{position:fixed;inset:0;z-index:100;background:rgba(10,10,10,.9);display:flex;align-items:center;justify-content:center;padding:56px 16px 16px}
.lb .x{position:absolute;top:12px;right:14px;width:40px;height:40px;border-radius:50%;background:rgba(255,255,255,.12);color:#fff;font-size:22px;display:grid;place-items:center}
.lb .x:hover{background:rgba(255,255,255,.22)}
.lb .inner{width:min(1100px,100%);max-height:100%;display:flex;flex-direction:column;gap:12px;color:#eee}
.lb .frame{position:relative;width:100%;aspect-ratio:16/9;background:#000;border-radius:10px;overflow:hidden}
.lb .frame.tall{aspect-ratio:9/16;width:auto;height:min(78vh,100%);max-width:100%;align-self:center}
.lb iframe{position:absolute;inset:0;width:100%;height:100%;border:0}
.lb .img{max-height:calc(100vh - 200px);object-fit:contain;align-self:center;border-radius:8px;width:auto}
.lb .cap2{display:flex;gap:12px;align-items:center;flex-wrap:wrap;font-size:14px;line-height:1.45}
.lb .cap2 .t{flex:1;min-width:200px}
.lb .cap2 .t small{display:block;color:#aaa;font-size:12.5px;margin-top:2px}
.lb .btn{background:#fff;color:#111;border-color:#fff}
.toast{position:fixed;left:50%;bottom:24px;transform:translate(-50%,20px);background:var(--ink);color:var(--bg);font-size:14px;font-weight:500;padding:10px 18px;border-radius:999px;opacity:0;pointer-events:none;transition:opacity .2s,transform .2s;z-index:200}
.toast.on{opacity:1;transform:translate(-50%,0)}

@media (max-width:640px){
  .wrap{padding:0 16px}
  .mast{padding:32px 0 14px}
  .controls .wrap{gap:8px}
  .search{flex-basis:100%}
  .search kbd{display:none}
  .seg{flex:1}
  .seg button{padding:7px 10px;font-size:13px}
  .starfilter{padding:8px 10px}
  .starfilter .lbl{position:absolute;width:1px;height:1px;overflow:hidden;clip:rect(0 0 0 0)}
  .premise p{font-size:15px}
  .group{padding-top:28px}
  .group-h h2{font-size:26px}
  .grid{grid-template-columns:1fr;gap:16px}
  .hero{padding:28px 0 18px}
  .sec{padding-top:28px}
  .sec>h2{font-size:27px}
  .prose{font-size:18px}
  .myth,.risk{grid-template-columns:1fr}
  .beats,.beats tbody,.beats tr,.beats td{display:block;width:auto!important}
  .beats thead{display:none}
  .beats tr{border-top:1px solid var(--line);padding:12px 14px}
  .beats tr:first-child{border-top:0}
  .beats td{border:0;padding:3px 0}
  .beats td.vi::before,.beats td.ov::before{display:block;font:700 10.5px var(--sans);letter-spacing:.08em;text-transform:uppercase;color:var(--ink3);margin-top:6px}
  .beats td.vi::before{content:"Visual"}
  .beats td.ov::before{content:"On screen"}
  .gallery{columns:2 140px;column-gap:10px}
  .videos{grid-template-columns:1fr 1fr;gap:14px 10px}
  .vid .why{display:none}
  .vid .tt{font-size:13.5px}
  .lens{padding:18px}
  .lens .hook{font-size:22px}
  .pn{grid-template-columns:1fr;padding:40px 0 56px}
  .pn .nx{grid-column:auto}
  .bleed{width:auto;left:auto;transform:none}
}
"""

JS = r"""
(function(){
'use strict';
var SUMMARY = [];
try { SUMMARY = JSON.parse(document.getElementById('summary').textContent) || []; } catch(e) { SUMMARY = []; }
var BY_ID = {}; SUMMARY.forEach(function(s){ BY_ID[s.id] = s; });
var READY = SUMMARY.filter(function(s){ return s.ready; });
var TABS = []; SUMMARY.forEach(function(s){ if (TABS.indexOf(s.tab) < 0) TABS.push(s.tab); });
var cache = {};
var homeEl = document.getElementById('home'), ideaEl = document.getElementById('idea'), lb = document.getElementById('lb'), toastEl = document.getElementById('toast');
if ('scrollRestoration' in history) history.scrollRestoration = 'manual';

/* ---------- defensive helpers ---------- */
function isObj(v){ return v !== null && typeof v === 'object' && !Array.isArray(v); }
function S(v){
  if (v == null) return '';
  if (typeof v === 'string') return v.trim();
  if (typeof v === 'number' || typeof v === 'boolean') return String(v);
  if (Array.isArray(v)) return v.map(S).filter(Boolean).join(', ');
  if (isObj(v)) {
    var ks = ['text','name','title','value','line','label','idea','fact','event','note','verdict','query'];
    for (var i = 0; i < ks.length; i++) if (v[ks[i]] != null) return S(v[ks[i]]);
    return Object.keys(v).map(function(k){ return S(v[k]); }).filter(Boolean).join(' · ');
  }
  return '';
}
function A(v){
  if (v == null || v === '') return [];
  if (Array.isArray(v)) return v.filter(function(x){ return x != null && x !== ''; });
  if (isObj(v)) {
    var vals = Object.keys(v).map(function(k){ return v[k]; });
    if (vals.length && vals.every(function(x){ return x !== null && typeof x === 'object'; })) return vals;
    return [v];
  }
  if (typeof v === 'string' && v.indexOf('\n') >= 0) return v.split(/\n+/).map(function(x){ return x.replace(/^\s*[-*•]\s*/, '').trim(); }).filter(Boolean);
  return [v];
}
function O(v){ return isObj(v) ? v : {}; }
function R(v, key){ if (isObj(v)) return v; var o = {}; o[key] = v; return o; }
function U(u){
  u = S(u); if (!u) return null;
  try { var x = new URL(u); return (x.protocol === 'http:' || x.protocol === 'https:') ? x.href : null; } catch(e) { return null; }
}
function host(u){ try { return new URL(u).hostname.replace(/^www\./, ''); } catch(e) { return ''; } }
function num(v){
  if (typeof v === 'number') return v;
  var s = S(v).replace(/,/g, ''); if (/^\d+(\.\d+)?$/.test(s)) return parseFloat(s); return NaN;
}
function fmtNum(v){
  var n = num(v); if (isNaN(n)) return S(v);
  function f(x, s){ return (x >= 100 ? Math.round(x) : Math.round(x * 10) / 10) + s; }
  if (n >= 1e9) return f(n / 1e9, 'B'); if (n >= 1e6) return f(n / 1e6, 'M'); if (n >= 1e3) return f(n / 1e3, 'K'); return String(Math.round(n));
}
function fmtDur(v){
  var n = num(v); if (isNaN(n) || n <= 0) return S(v);
  n = Math.round(n); var h = Math.floor(n / 3600), m = Math.floor(n % 3600 / 60), s = n % 60;
  return (h ? h + ':' + String(m).padStart(2, '0') : m) + ':' + String(s).padStart(2, '0');
}
function steps(v){
  if (Array.isArray(v)) return A(v).map(S).filter(Boolean);
  var s = S(v); if (!s) return [];
  if (/(^|\s)1[\).]\s/.test(s) && /\s2[\).]\s/.test(s)) return s.split(/(?:^|\s)\d{1,2}[\).]\s+/).map(function(x){ return x.trim(); }).filter(Boolean);
  return A(s).map(S);
}
function verdictKey(v){
  v = S(v).toLowerCase();
  if (!v) return null;
  if (v.indexOf('partly') >= 0 || v.indexOf('partial') >= 0) return 'partly';
  if (v.indexOf('outdated') >= 0) return 'outdated';
  if (v.indexOf('shaky') >= 0 || v.indexOf('false') >= 0) return 'shaky';
  if (v.indexOf('hold') >= 0) return 'holds';
  return 'other';
}
function tabClass(t){ t = S(t).toLowerCase(); if (t.indexOf('rcb') >= 0) return 't-rcb'; if (t.indexOf('cricket') >= 0) return 't-cric'; return 't-info'; }

/* ---------- DOM ---------- */
function h(tag, props){
  var el = document.createElement(tag);
  if (props) for (var k in props) {
    var v = props[k]; if (v == null || v === false) continue;
    if (k === 'class') el.className = v;
    else if (k === 'text') el.textContent = v;
    else if (k.slice(0, 2) === 'on') el.addEventListener(k.slice(2), v);
    else el.setAttribute(k, v === true ? '' : v);
  }
  for (var i = 2; i < arguments.length; i++) add(el, arguments[i]);
  return el;
}
function add(el, c){
  if (c == null || c === false || c === '') return;
  if (Array.isArray(c)) { c.forEach(function(x){ add(el, x); }); return; }
  el.appendChild(c instanceof Node ? c : document.createTextNode(String(c)));
}
function link(u, text, cls){
  var href = U(u);
  if (!href) return text ? h('span', {class: cls}, text) : null;
  return h('a', {href: href, target: '_blank', rel: 'noopener noreferrer', class: cls}, text || host(href));
}
function svg(path, size){
  var s = document.createElementNS('http://www.w3.org/2000/svg', 'svg');
  s.setAttribute('viewBox', '0 0 24 24'); s.setAttribute('width', size || 16); s.setAttribute('height', size || 16);
  s.setAttribute('fill', 'none'); s.setAttribute('stroke', 'currentColor'); s.setAttribute('stroke-width', '2'); s.setAttribute('stroke-linecap', 'round'); s.setAttribute('stroke-linejoin', 'round');
  s.innerHTML = path; return s;
}
var I_STAR = '<path d="M12 3.5l2.6 5.3 5.9.9-4.3 4.1 1 5.8L12 16.9l-5.2 2.7 1-5.8-4.3-4.1 5.9-.9z"/>';
var I_SEARCH = '<circle cx="11" cy="11" r="7"/><path d="M20 20l-3.5-3.5"/>';
var I_BACK = '<path d="M15 18l-6-6 6-6"/>';
var I_PLAY = '<path d="M8 5v14l11-7z" fill="currentColor"/>';
function badge(verdict){
  var k = verdictKey(verdict); if (!k) return null;
  return h('span', {class: 'badge v-' + k}, S(verdict));
}

/* ---------- copy + toast ---------- */
var toastT;
function toast(msg){ toastEl.textContent = msg; toastEl.classList.add('on'); clearTimeout(toastT); toastT = setTimeout(function(){ toastEl.classList.remove('on'); }, 1400); }
function copy(text, msg){
  text = String(text || '');
  function fallback(){
    var ta = h('textarea', {style: 'position:fixed;opacity:0;top:0;left:0'}); ta.value = text; document.body.appendChild(ta); ta.select();
    try { document.execCommand('copy'); } catch(e) {} ta.remove(); toast(msg || 'Copied');
  }
  if (navigator.clipboard && window.isSecureContext) navigator.clipboard.writeText(text).then(function(){ toast(msg || 'Copied'); }, fallback);
  else fallback();
}
function copyBtn(text, label){ return h('button', {class: 'btn sm', type: 'button', onclick: function(e){ e.stopPropagation(); copy(typeof text === 'function' ? text() : text); }}, label || 'Copy'); }

/* ---------- stars ---------- */
var stars = {};
try { (JSON.parse(localStorage.getItem('cb-stars') || '[]') || []).forEach(function(id){ stars[id] = 1; }); } catch(e) {}
function saveStars(){ try { localStorage.setItem('cb-stars', JSON.stringify(Object.keys(stars))); } catch(e) {} }

/* ---------- home ---------- */
var state = {tab: 'All', q: '', starred: false};
var homeBuilt = false, homeY = 0, cardEls = [];
function buildHome(){
  homeBuilt = true;
  var ready = READY.length, total = SUMMARY.length;
  var input = h('input', {type: 'search', placeholder: 'Search ideas, people, angles', 'aria-label': 'Search ideas', autocomplete: 'off', id: 'q'});
  input.addEventListener('input', function(){ state.q = input.value; applyFilter(); });
  var segBtns = ['All'].concat(TABS).map(function(t){
    return h('button', {type: 'button', 'aria-pressed': String(t === state.tab), onclick: function(){ state.tab = t; segBtns.forEach(function(b){ b.setAttribute('aria-pressed', String(b.textContent === t)); }); applyFilter(); }}, t);
  });
  var starBtn = h('button', {type: 'button', class: 'starfilter', 'aria-pressed': 'false', 'aria-label': 'Show shortlisted only', onclick: function(){ state.starred = !state.starred; starBtn.setAttribute('aria-pressed', String(state.starred)); applyFilter(); }}, svg(I_STAR, 15), h('span', {class: 'lbl'}, 'Shortlisted'));
  homeEl.appendChild(h('header', {class: 'mast wrap'},
    h('h1', null, 'Content Bible'),
    h('p', {class: 'count'}, h('b', null, ready + ' of ' + total), ' ready. Tap an idea to open its research.')));
  homeEl.appendChild(h('div', {class: 'controls'}, h('div', {class: 'wrap'},
    h('label', {class: 'search'}, svg(I_SEARCH, 16), input, h('kbd', null, '/')),
    h('div', {class: 'seg', role: 'group', 'aria-label': 'Filter by tab'}, segBtns), starBtn)));
  var main = h('main', {class: 'wrap'});
  TABS.forEach(function(t){
    var items = SUMMARY.filter(function(s){ return s.tab === t; });
    var nReady = items.filter(function(s){ return s.ready; }).length;
    var grid = h('div', {class: 'grid'});
    var g = h('section', {class: 'group ' + tabClass(t)}, h('div', {class: 'group-h'}, h('h2', null, t), h('span', null, nReady + ' of ' + items.length + ' ready')), grid);
    g._tab = t; g._cards = [];
    items.forEach(function(s){ var c = card(s); c._s = s; g._cards.push(c); cardEls.push(c); grid.appendChild(c); });
    main.appendChild(g);
  });
  main.appendChild(h('div', {class: 'empty', id: 'empty', hidden: true}, 'Nothing matches. Clear the search or switch tabs.'));
  homeEl.appendChild(main);
  homeEl.appendChild(h('footer', {class: 'foot wrap'}, 'Press / to search. Arrow keys move between ideas. Esc goes back.'));
  applyFilter();
}
function card(s){
  if (!s.ready) {
    return h('article', {class: 'card off'}, h('div', {class: 'card-b'}, h('span', {class: 'pulse'}, 'Researching'), h('h3', null, s.title)));
  }
  var cover = h('div', {class: 'cover'});
  var ph = h('div', {class: 'ph'}, (S(s.title).charAt(0) || '?'));
  var cu = U(s.cover);
  if (cu) {
    var img = h('img', {src: cu, alt: '', loading: 'lazy', decoding: 'async', referrerpolicy: 'no-referrer'});
    img.addEventListener('error', function(){ img.remove(); cover.appendChild(ph); });
    cover.appendChild(img);
  } else cover.appendChild(ph);
  var c = O(s.counts);
  var starB = h('button', {class: 'star', type: 'button', 'aria-label': 'Shortlist', 'aria-pressed': String(!!stars[s.id]), onclick: function(e){
    e.preventDefault(); e.stopPropagation();
    if (stars[s.id]) delete stars[s.id]; else stars[s.id] = 1;
    starB.setAttribute('aria-pressed', String(!!stars[s.id])); saveStars();
    toast(stars[s.id] ? 'Added to shortlist' : 'Removed from shortlist');
    if (state.starred) applyFilter();
  }}, svg(I_STAR, 18));
  function cnt(n, w){ return n ? n + ' ' + w : null; }
  var meta = [cnt(c.lenses, 'lenses'), cnt(c.videos, 'videos'), cnt(c.images, 'images'), cnt(c.quotes, 'quotes')].filter(Boolean).join(' · ');
  return h('article', {class: 'card'}, cover, starB,
    h('div', {class: 'card-b'},
      h('h3', null, h('a', {href: '#/' + encodeURIComponent(s.id)}, s.title)),
      s.one_liner ? h('p', {class: 'ol'}, s.one_liner) : null,
      h('div', {class: 'meta'}, badge(s.verdict), meta ? h('span', null, meta) : null)));
}
function applyFilter(){
  var q = state.q.trim().toLowerCase(), any = false;
  homeEl.querySelectorAll('.group').forEach(function(g){
    var vis = 0;
    var tabOk = state.tab === 'All' || state.tab === g._tab;
    g._cards.forEach(function(c){
      var s = c._s, ok = tabOk;
      if (ok && state.starred) ok = !!stars[s.id];
      if (ok && q) ok = [s.title, s.one_liner, (s.people || []).join(' ')].join(' ').toLowerCase().indexOf(q) >= 0;
      c.hidden = !ok; if (ok) vis++;
    });
    g.hidden = !vis; if (vis) any = true;
  });
  var e = document.getElementById('empty'); if (e) e.hidden = any;
}

/* ---------- idea sections ---------- */
function sub(t){ return h('h3', {class: 'sub'}, t); }
function paras(s, cls){ return A(S(s).split(/\n\s*\n/)).map(function(p){ return h('p', {class: cls}, S(p)); }); }

var SECTIONS = [
 ['draft', 'Draft script', function(b){
   var d = b.draft_script;
   if (!isObj(d)) return null;
   var out = [];
   var hooks = A(d.hooks).map(function(x){ return R(x, 'vo'); }).filter(function(x){ return S(x.vo); });
   var body = A(d.body).map(function(x){ return R(x, 'vo'); }).filter(function(x){ return S(x.vo); });
   var rec = parseInt(d.recommended_hook, 10); if (isNaN(rec) || rec < 0 || rec >= hooks.length) rec = 0;
   var bodyVo = body.map(function(x){ return S(x.vo); }).join('\n');
   function fullWith(hk){ return [S(hk.vo), S(hk.bridge)].filter(Boolean).join('\n') + '\n' + bodyVo; }
   var meta = [S(d.length_sec) ? S(d.length_sec) + 's' : '', S(d.word_count) ? S(d.word_count) + ' words' : ''].filter(Boolean);
   out.push(h('div', {class: 'callout'}, h('div', {class: 'h'}, S(d.working_title) || 'Draft'),
     h('p', null, h('span', {class: 'lab'}, 'Lens'), ' ', S(d.lens)), S(d.why_this_lens) ? h('p', null, S(d.why_this_lens)) : null,
     meta.length ? h('div', {class: 'chips'}, meta.map(function(m){ return h('span', {class: 'chip'}, m); })) : null));
   if (hooks.length) {
     out.push(sub('Hooks: first 3 seconds (' + hooks.length + ' options)'));
     out.push(h('div', {class: 'cards'}, hooks.map(function(hk, i){
       return h('div', {class: 'box'},
         h('div', {class: 'chips'}, h('span', {class: 'chip'}, S(hk.type) || 'hook'), i === rec ? h('span', {class: 'chip'}, 'Recommended') : null),
         h('div', {class: 'n', style: 'font-size:1.25em;line-height:1.3;margin:8px 0'}, S(hk.vo)),
         S(hk.text_overlay) ? h('div', {class: 'b'}, h('span', {class: 'lab'}, 'On screen'), ' ', S(hk.text_overlay)) : null,
         S(hk.visual) ? h('div', {class: 'b'}, h('span', {class: 'lab'}, 'Visual'), ' ', S(hk.visual)) : null,
         S(hk.bridge) ? h('div', {class: 'b'}, h('span', {class: 'lab'}, 'Then say'), ' ', S(hk.bridge)) : null,
         S(hk.why) ? h('div', {class: 'b'}, h('span', {class: 'lab'}, 'Why'), ' ', S(hk.why)) : null,
         h('div', {style: 'margin-top:8px'}, copyBtn(fullWith(hk), 'Copy script with this hook')));
     })));
   }
   if (body.length) {
     out.push(h('h3', {class: 'sub', style: 'display:flex;align-items:center;gap:12px'}, 'Script', copyBtn(S(d.full_vo) || (hooks.length ? fullWith(hooks[rec]) : bodyVo), 'Copy full VO')));
     var rows = [];
     if (hooks.length) rows.push({t: '0-3s', vo: S(hooks[rec].vo), visual: S(hooks[rec].visual), text_overlay: S(hooks[rec].text_overlay)});
     rows = rows.concat(body);
     out.push(h('div', {class: 'script'}, h('table', {class: 'beats'}, h('thead', null, h('tr', null, h('th', null, 'Time'), h('th', null, 'Voiceover'), h('th', null, 'Visual'), h('th', null, 'On screen'))),
       h('tbody', null, rows.map(function(x){ return h('tr', null, h('td', {class: 't'}, S(x.t)), h('td', {class: 'vo'}, S(x.vo)), h('td', {class: 'vi'}, S(x.visual)), h('td', {class: 'ov'}, S(x.text_overlay))); })))));
   }
   if (S(d.cta)) { out.push(sub('Closing question')); out.push(h('div', {class: 'cap'}, h('span', null, S(d.cta)), copyBtn(S(d.cta)))); }
   if (S(d.caption)) { out.push(sub('Caption')); out.push(h('div', {class: 'cap'}, h('span', null, S(d.caption)), copyBtn(S(d.caption)))); }
   var fc = A(d.fact_check).map(function(x){ return R(x, 'claim'); }).filter(function(x){ return S(x.claim); });
   if (fc.length) { out.push(sub('Fact check (' + fc.length + ')')); out.push(h('ol', {class: 'sources'}, fc.map(function(c){ return h('li', null, S(c.claim), ' ', U(c.source_url) ? link(c.source_url, host(U(c.source_url))) : null, S(c.confidence) ? h('span', {class: 'p'}, S(c.confidence)) : null); }))); }
   var sn = A(d.shoot_notes).map(S).filter(Boolean);
   if (sn.length) { out.push(sub('Shoot notes')); out.push(h('ul', null, sn.map(function(x){ return h('li', null, x); }))); }
   return out.length ? out : null;
 }],
 ['story', 'Story', function(b){
   var t = S(b.backstory); if (!t) return null;
   return h('div', {class: 'prose'}, t.split(/\n\s*\n/).map(function(p){ return p.trim() ? h('p', null, p.trim()) : null; }));
 }],
 ['facts', 'Facts', function(b){
   var xs = A(b.key_facts).map(function(x){ return R(x, 'fact'); }).filter(function(x){ return S(x.fact); });
   if (!xs.length) return null;
   return [h('ol', {class: 'facts'}, xs.map(function(x){
     return h('li', null, h('div', {class: 't'}, S(x.fact)),
       (S(x.source) || U(x.url) || S(x.date)) ? h('div', {class: 'm'}, link(x.url, S(x.source) || host(U(x.url) || '') || 'source', 'src'), S(x.date) ? h('span', {class: 'small muted'}, S(x.date)) : null) : null);
   }))].concat([]).concat([xs.length]);
 }],
 ['numbers', 'Numbers', function(b){
   var xs = A(b.numbers).map(function(x){ return R(x, 'value'); }).filter(function(x){ return S(x.value) || S(x.label); });
   if (!xs.length) return null;
   return [h('div', {class: 'tiles'}, xs.map(function(x){
     return h('div', {class: 'tile'}, h('div', {class: 'v'}, S(x.value)), S(x.label) ? h('div', {class: 'l'}, S(x.label)) : null,
       S(x.context) ? h('div', {class: 'c'}, S(x.context)) : null, U(x.url) ? link(x.url, host(U(x.url)), 'src') : null);
   })), xs.length];
 }],
 ['timeline', 'Timeline', function(b){
   var xs = A(b.timeline).map(function(x){ return R(x, 'event'); }).filter(function(x){ return S(x.event) || S(x.date); });
   if (!xs.length) return null;
   return [h('ol', {class: 'tl'}, xs.map(function(x){ return h('li', null, h('div', {class: 'd'}, S(x.date)), h('div', {class: 'e'}, S(x.event))); })), xs.length];
 }],
 ['people', 'People', function(b){
   var xs = A(b.people).map(function(x){ return R(x, 'name'); }).filter(function(x){ return S(x.name); });
   if (!xs.length) return null;
   return [h('div', {class: 'people'}, xs.map(function(x){
     return h('div', {class: 'person'}, h('div', {class: 'n'}, S(x.name)), S(x.role) ? h('div', {class: 'r'}, S(x.role)) : null, S(x.why_matters) ? h('div', {class: 'w'}, S(x.why_matters)) : null);
   })), xs.length];
 }],
 ['audience', 'Audience', function(b){
   var a = isObj(b.audience_talk) ? b.audience_talk : {summary: b.audience_talk};
   var out = [], nq = 0;
   if (S(a.summary)) out.push(paras(a.summary, 'para'));
   var themes = A(a.themes).map(function(x){ return R(x, 'theme'); }).filter(function(x){ return S(x.theme) || A(x.quotes).length; });
   if (themes.length) {
     out.push(sub('What people say'));
     themes.forEach(function(t){
       var share = S(t.share).toLowerCase();
       var qs = A(t.quotes).map(function(q){ return R(q, 'text'); }).filter(function(q){ return S(q.text); });
       nq += qs.length;
       out.push(h('div', {class: 'theme'},
         h('div', {class: 'th'}, h('h4', null, S(t.theme)), share ? h('span', {class: 'chip sh-' + share.replace(/[^a-z]/g, '')}, share) : null),
         S(t.what_they_say) ? h('p', {class: 'say'}, S(t.what_they_say)) : null,
         qs.length ? h('div', {class: 'quotes'}, qs.map(function(q){
           var likes = num(q.likes);
           return h('div', {class: 'quote'}, h('div', {class: 'q'}, S(q.text)),
             h('div', {class: 'f'}, S(q.platform) ? h('span', {class: 'chip'}, S(q.platform)) : null,
               !isNaN(likes) && likes > 0 ? h('span', null, fmtNum(likes) + ' likes') : (S(q.likes) && isNaN(likes) ? h('span', null, S(q.likes)) : null),
               U(q.url) ? link(q.url, 'Open', 'src') : null));
         })) : null));
     });
   }
   var qa = A(a.questions_people_ask).map(S).filter(Boolean);
   if (qa.length) { out.push(sub('Questions people ask')); out.push(h('ol', {class: 'qs'}, qa.map(function(q){ return h('li', null, q); }))); }
   if (S(a.search_and_trend_notes)) { out.push(h('div', {style: 'height:28px'})); out.push(h('div', {class: 'callout'}, h('div', {class: 'h'}, 'Search and trend notes'), h('p', null, S(a.search_and_trend_notes)))); }
   if (!out.length) return null;
   return [out, nq ? nq + ' quotes' : null];
 }],
 ['perception', 'Perception', function(b){
   var p = isObj(b.perception) ? b.perception : {mainstream_view: b.perception};
   var out = [];
   if (S(p.mainstream_view)) { out.push(sub('Mainstream view')); out.push(h('p', {class: 'pull'}, S(p.mainstream_view))); }
   var camps = A(p.camps).map(function(x){ return R(x, 'name'); }).filter(function(x){ return S(x.name) || S(x.believes); });
   if (camps.length) { out.push(sub('Camps')); out.push(h('div', {class: 'cards'}, camps.map(function(c){
     return h('div', {class: 'box'}, h('div', {class: 'n'}, S(c.name)), S(c.believes) ? h('div', {class: 'b'}, S(c.believes)) : null, S(c.who) ? h('div', {class: 'w'}, 'Who: ' + S(c.who)) : null);
   }))); }
   var myths = A(p.myths).map(function(x){ return R(x, 'myth'); }).filter(function(x){ return S(x.myth); });
   if (myths.length) { out.push(sub('Myths vs reality')); out.push(h('div', {class: 'myths'}, myths.map(function(m){
     return h('div', {class: 'myth'}, h('div', {class: 'my'}, h('span', {class: 'lab'}, 'Myth'), S(m.myth)),
       h('div', {class: 're'}, h('span', {class: 'lab'}, 'Reality'), S(m.reality), U(m.url) ? h('div', null, link(m.url, host(U(m.url)), 'src')) : null));
   }))); }
   var nb = A(p.what_nobody_is_saying).map(S).filter(Boolean);
   if (nb.length) { out.push(h('div', {style: 'height:32px'})); out.push(h('div', {class: 'nobody'}, h('div', {class: 'h'}, 'What nobody is saying'), h('ol', null, nb.map(function(x){ return h('li', null, x); })))); }
   return out.length ? out : null;
 }],
 ['lenses', 'Lenses', function(b){
   var xs = A(b.lenses).map(function(x){ return R(x, 'name'); }).filter(function(x){ return S(x.name) || S(x.hook) || S(x.angle); });
   if (!xs.length) return null;
   return [h('div', {class: 'lenses'}, xs.map(function(l, i){
     var st = steps(l.structure);
     var kv = [['Why', l.why_it_could_work], ['Risk', l.risk]].filter(function(x){ return S(x[1]); });
     return h('article', {class: 'lens'},
       h('div', {class: 'top'}, h('span', {class: 'nm'}, S(l.name) || 'Lens'), h('span', {class: 'idx'}, String(i + 1).padStart(2, '0'))),
       S(l.hook) ? h('p', {class: 'hook'}, S(l.hook)) : null,
       S(l.angle) ? h('p', {class: 'angle'}, S(l.angle)) : null,
       st.length > 1 ? h('ol', null, st.map(function(s){ return h('li', null, s); })) : (st.length ? h('p', {class: 'angle'}, st[0]) : null),
       (S(l.emotion) || S(l.fit)) ? h('div', {class: 'chips'}, S(l.emotion) ? h('span', {class: 'chip acc'}, S(l.emotion)) : null, S(l.fit) ? h('span', {class: 'chip'}, S(l.fit)) : null) : null,
       kv.length ? h('dl', {class: 'kv'}, kv.map(function(x){ return [h('dt', null, x[0]), h('dd', null, S(x[1]))]; })) : null);
   })), xs.length];
 }],
 ['hooks', 'Hooks', function(b){
   var xs = A(b.hooks).map(function(x){ return R(x, 'line'); }).filter(function(x){ return S(x.line); });
   if (!xs.length) return null;
   var groups = {}, order = [];
   xs.forEach(function(x){ var t = S(x.type).toLowerCase() || 'other'; if (!groups[t]) { groups[t] = []; order.push(t); } groups[t].push(x); });
   order.sort(function(a, c){ return groups[c].length - groups[a].length; });
   return [h('p', {class: 'small muted', style: 'margin:-8px 0 18px'}, 'Tap a hook to copy it.'), order.map(function(t){
     return h('div', {class: 'hookgrp'}, sub(t + ' (' + groups[t].length + ')'), h('div', {class: 'hooks'}, groups[t].map(function(x){
       var row = h('button', {type: 'button', class: 'hook-row', onclick: function(){ copy(S(x.line)); row.classList.add('done'); row.lastChild.textContent = 'Copied'; }}, h('span', null, S(x.line)), h('em', null, 'Copy'));
       return row;
     })));
   }), xs.length];
 }],
 ['scripts', 'Scripts', function(b){
   var xs = A(b.scripts).map(function(x){ return R(x, 'lens'); });
   xs = xs.filter(function(x){ return A(x.beats).length || S(x.lens); });
   if (!xs.length) return null;
   return [xs.map(function(sc, i){
     var beats = A(sc.beats).map(function(x){ return R(x, 'vo'); });
     var vo = beats.map(function(x){ return S(x.vo); }).filter(Boolean).join('\n');
     return h('div', {class: 'script'},
       h('div', {class: 'sh'}, h('h4', null, S(sc.lens) || ('Script ' + (i + 1))), S(sc.length_sec) ? h('span', {class: 'chip'}, S(sc.length_sec) + 's') : null, vo ? copyBtn(vo, 'Copy VO') : null),
       beats.length ? h('table', {class: 'beats'}, h('thead', null, h('tr', null, h('th', null, 'Time'), h('th', null, 'Voiceover'), h('th', null, 'Visual'), h('th', null, 'On screen'))),
         h('tbody', null, beats.map(function(x){ return h('tr', null, h('td', {class: 't'}, S(x.t)), h('td', {class: 'vo'}, S(x.vo)), h('td', {class: 'vi'}, S(x.visual)), h('td', {class: 'ov'}, S(x.text_overlay))); }))) : null);
   }), xs.length];
 }],
 ['visuals', 'Visuals', function(b){
   var v = isObj(b.visuals) ? b.visuals : {direction: b.visuals};
   var out = [];
   if (S(v.direction)) out.push(h('div', {class: 'callout'}, h('div', {class: 'h'}, 'Direction'), h('p', null, S(v.direction))));
   var imgs = A(v.images).map(function(x){ return R(x, 'url'); }).filter(function(x){ return U(x.url); });
   if (imgs.length) {
     out.push(sub('Images (' + imgs.length + ')'));
     out.push(h('div', {class: 'gallery bleed'}, imgs.map(function(im){
       var img = h('img', {src: U(im.url), alt: S(im.caption), loading: 'lazy', decoding: 'async', referrerpolicy: 'no-referrer'});
       var fig = h('figure', {class: 'ph-tile'}, h('button', {type: 'button', 'aria-label': 'Open image', onclick: function(){ openImage(im); }}, img),
         (S(im.caption) || S(im.use) || S(im.credit)) ? h('figcaption', null, S(im.caption) ? h('div', null, S(im.caption)) : null, S(im.use) ? h('div', {class: 'use'}, 'Use: ' + S(im.use)) : null, S(im.credit) ? h('div', {class: 'cr'}, S(im.credit)) : null) : null);
       img.addEventListener('error', function(){ fig.hidden = true; });
       return fig;
     })));
   }
   var shots = A(v.shot_list).map(function(x){ return R(x, 'shot'); }).filter(function(x){ return S(x.shot); });
   if (shots.length) { out.push(sub('Shot list (' + shots.length + ')')); out.push(h('div', {class: 'list2'}, shots.map(function(s){
     return h('div', null, h('div', {class: 'a'}, S(s.shot)), S(s.how) ? h('div', null, h('span', {class: 'chip acc'}, S(s.how))) : h('div'), S(s.note) ? h('div', {class: 'b'}, S(s.note)) : null);
   }))); }
   var gfx = A(v.graphics).map(function(x){ return R(x, 'idea'); }).filter(function(x){ return S(x.idea) || S(x.data); });
   if (gfx.length) { out.push(sub('Graphics')); out.push(h('div', {class: 'gfx'}, gfx.map(function(g){ return h('div', {class: 'box'}, h('div', {class: 'n'}, S(g.idea)), S(g.data) ? h('div', {class: 'b'}, S(g.data)) : null); }))); }
   var qs = A(v.image_searches).map(function(x){ return R(x, 'query'); }).filter(function(x){ return S(x.query) || S(x.label); });
   if (qs.length) { out.push(sub('Image searches')); out.push(h('div', {class: 'chips'}, qs.map(function(q){
     var query = S(q.query) || S(q.label);
     return h('a', {class: 'chip acc', href: 'https://www.google.com/search?tbm=isch&q=' + encodeURIComponent(query), target: '_blank', rel: 'noopener noreferrer', title: query}, S(q.label) || query);
   }))); }
   var pr = A(v.ai_image_prompts).map(S).filter(Boolean);
   if (pr.length) { out.push(sub('AI image prompts')); out.push(h('div', {class: 'prompts'}, pr.map(function(p){ return h('div', {class: 'prompt'}, h('span', null, p), copyBtn(p)); }))); }
   var snd = A(v.sound).map(S).filter(Boolean);
   if (snd.length) { out.push(sub('Sound')); out.push(h('ul', {class: 'qs'}, snd.map(function(s){ return h('li', null, s); }))); }
   return out.length ? [out, imgs.length ? imgs.length + ' images' : null] : null;
 }],
 ['videos', 'Videos', function(b){
   var xs = A(b.videos).map(function(x){ return R(x, 'id'); }).filter(function(x){ return /^[A-Za-z0-9_-]{6,20}$/.test(S(x.id)); });
   if (!xs.length) return null;
   var kinds = {}, korder = [];
   xs.forEach(function(x){ var k = S(x.kind).toLowerCase() || 'other'; x._k = k; if (!kinds[k]) { kinds[k] = 0; korder.push(k); } kinds[k]++; });
   korder.sort(function(a, c){ return kinds[c] - kinds[a]; });
   var grid = h('div', {class: 'videos'});
   var cards = xs.map(function(x){
     var id = S(x.id), dur = fmtDur(x.duration_s), views = num(x.views);
     var c = h('button', {type: 'button', class: 'vid', onclick: function(){ openVideo(x); }},
       h('div', {class: 'th'}, h('img', {src: 'https://i.ytimg.com/vi/' + id + '/mqdefault.jpg', alt: '', loading: 'lazy', decoding: 'async', referrerpolicy: 'no-referrer'}),
         dur ? h('span', {class: 'du'}, dur) : null, h('div', {class: 'play'}, h('span', null, svg(I_PLAY, 20)))),
       h('div', {class: 'tt'}, S(x.title) || id),
       h('div', {class: 'ch'}, [S(x.channel), !isNaN(views) ? fmtNum(views) + ' views' : ''].filter(Boolean).join(' · ')),
       h('div', null, h('span', {class: 'chip'}, x._k)),
       S(x.why) ? h('div', {class: 'why'}, S(x.why)) : null,
       S(x.moment) ? h('div', {class: 'mo'}, 'Clip: ' + S(x.moment)) : null);
     c._k = x._k; grid.appendChild(c); return c;
   });
   var cur = 'all';
   var fbtns = [['all', 'All', xs.length]].concat(korder.map(function(k){ return [k, k, kinds[k]]; })).map(function(f){
     return h('button', {type: 'button', class: 'chip', 'aria-pressed': String(f[0] === cur), onclick: function(){
       cur = f[0]; fbtns.forEach(function(bb){ bb.setAttribute('aria-pressed', String(bb._k === cur)); });
       cards.forEach(function(c){ c.hidden = !(cur === 'all' || c._k === cur); });
     }}, f[1] + ' ' + f[2]);
   });
   fbtns.forEach(function(bb, i){ bb._k = i ? korder[i - 1] : 'all'; });
   return [[korder.length > 1 ? h('div', {class: 'chips vfilters'}, fbtns) : null, h('div', {class: 'bleed'}, grid)], xs.length];
 }],
 ['creators', 'Creators', function(b){
   var xs = A(b.creator_refs).map(function(x){ return R(x, 'name'); }).filter(function(x){ return S(x.name); });
   if (!xs.length) return null;
   return [h('div', {class: 'cards'}, xs.map(function(c){
     return h('div', {class: 'box'}, h('div', {class: 'n'}, S(c.name)), S(c.platform) ? h('div', {class: 'w', style: 'margin-top:2px'}, S(c.platform)) : null,
       S(c.steal) ? h('div', {class: 'b'}, h('b', null, 'Steal: '), S(c.steal)) : null, U(c.url) ? h('div', {style: 'margin-top:10px'}, link(c.url, host(U(c.url)), 'src')) : null);
   })), xs.length];
 }],
 ['formats', 'Formats', function(b){
   var xs = A(b.format_ideas).map(function(x){ return R(x, 'format'); }).filter(function(x){ return S(x.format) || S(x.how); });
   if (!xs.length) return null;
   return [h('div', {class: 'cards'}, xs.map(function(f){ return h('div', {class: 'box'}, h('div', {class: 'n'}, S(f.format)), S(f.how) ? h('div', {class: 'b'}, S(f.how)) : null); })), xs.length];
 }],
 ['captions', 'Captions', function(b){
   var c = isObj(b.captions_and_cta) ? b.captions_and_cta : {captions: b.captions_and_cta};
   var out = [];
   var caps = A(c.captions).map(S).filter(Boolean), bait = A(c.comment_bait).map(S).filter(Boolean);
   var tags = A(c.hashtags).map(S).filter(Boolean);
   if (tags.length === 1 && /\s/.test(tags[0])) tags = tags[0].split(/[\s,]+/).filter(Boolean);
   tags = tags.map(function(t){ return t.charAt(0) === '#' ? t : '#' + t.replace(/\s+/g, ''); });
   function rows(list){ return list.map(function(x){ return h('div', {class: 'cap'}, h('span', null, x), copyBtn(x)); }); }
   if (caps.length) { out.push(sub('Captions')); out.push(rows(caps)); }
   if (bait.length) { out.push(sub('Comment bait')); out.push(rows(bait)); }
   if (tags.length) { out.push(h('h3', {class: 'sub', style: 'display:flex;align-items:center;gap:12px'}, 'Hashtags', copyBtn(tags.join(' '), 'Copy all'))); out.push(h('div', {class: 'chips'}, tags.map(function(t){ return h('button', {type: 'button', class: 'chip', onclick: function(){ copy(t); }}, t); }))); }
   return out.length ? out : null;
 }],
 ['risks', 'Risks', function(b){
   var xs = A(b.risks).map(function(x){ return R(x, 'risk'); }).filter(function(x){ return S(x.risk); });
   if (!xs.length) return null;
   return [xs.map(function(r){ return h('div', {class: 'risk'}, h('div', {class: 'rk'}, h('span', {class: 'lab'}, 'Risk'), S(r.risk)), h('div', null, h('span', {class: 'lab'}, 'Mitigation'), S(r.mitigation) || 'None given')); }), xs.length];
 }],
 ['more', 'More', function(b){
   var STD = {draft_script:1,id:1,tab:1,title:1,one_liner:1,premise_check:1,backstory:1,key_facts:1,numbers:1,timeline:1,people:1,audience_talk:1,perception:1,lenses:1,hooks:1,scripts:1,visuals:1,videos:1,creator_refs:1,format_ideas:1,captions_and_cta:1,risks:1,sources:1,gaps:1};
   function nice(k){ k = String(k).replace(/_/g, ' '); return k.charAt(0).toUpperCase() + k.slice(1); }
   function gen(v, depth){
     if (v === null || v === undefined || v === '') return null;
     if (typeof v !== 'object') {
       var t = String(v);
       if (/^https?:\/\/\S+$/.test(t)) return link(t, host(t));
       return h('span', null, t);
     }
     if (Array.isArray(v)) {
       if (!v.length) return null;
       if (v.every(function(x){ return typeof x !== 'object' || x === null; })) return h('ul', null, v.map(function(x){ return h('li', null, gen(x, depth + 1)); }));
       return h('div', {class: 'cards'}, v.map(function(x){ return h('div', {class: 'box'}, gen(x, depth + 1)); }));
     }
     return h('div', null, Object.keys(v).map(function(k){
       var c = gen(v[k], depth + 1);
       if (!c) return null;
       return h('div', {style: 'margin:6px 0'}, h('span', {class: 'lab'}, nice(k)), ' ', c);
     }));
   }
   var out = [];
   Object.keys(b).forEach(function(k){
     if (STD[k]) return;
     var c = gen(b[k], 0);
     if (c) { out.push(sub(nice(k))); out.push(c); }
   });
   return out.length ? out : null;
 }],
 ['sources', 'Sources', function(b){
   var xs = A(b.sources).map(function(x){ return R(x, 'url'); }).filter(function(x){ return U(x.url) || S(x.title); });
   if (!xs.length) return null;
   return [h('ol', {class: 'sources'}, xs.map(function(s){
     var t = S(s.title) || host(U(s.url) || '');
     return h('li', null, U(s.url) ? link(s.url, t) : t, h('span', {class: 'p'}, S(s.publisher) || host(U(s.url) || '')));
   })), xs.length];
 }],
 ['gaps', 'Gaps', function(b){
   var g = steps(b.gaps);
   if (!g.length) return null;
   return h('ol', {class: 'gaps'}, g.map(function(x){ return h('li', null, x); }));
 }]
];

function getBible(id){
  if (cache[id]) return cache[id];
  var el = document.getElementById('bible-' + id), b = {};
  try { b = JSON.parse(el.textContent); } catch(e) { b = {}; }
  if (!isObj(b)) b = {};
  return (cache[id] = b);
}

var spy = null;
function renderIdea(id){
  var s = BY_ID[id], b = getBible(id);
  ideaEl.className = 'view ' + tabClass(s.tab);
  ideaEl.replaceChildren();
  var navs = h('nav', {class: 'navs', 'aria-label': 'Sections'});
  ideaEl.appendChild(h('div', {class: 'bar'}, h('div', {class: 'wrap'},
    h('button', {type: 'button', class: 'back', onclick: goBack}, svg(I_BACK, 18), 'All ideas'), navs)));
  var main = h('main', {class: 'wrap'});
  ideaEl.appendChild(main);

  var pc = isObj(b.premise_check) ? b.premise_check : {note: b.premise_check};
  var at = O(b.audience_talk), nq = 0;
  A(at.themes).forEach(function(t){ nq += A(O(t).quotes).length; });
  var st = [['facts', A(b.key_facts).length], ['numbers', A(b.numbers).length], ['quotes', nq], ['lenses', A(b.lenses).length], ['hooks', A(b.hooks).length], ['videos', A(b.videos).length], ['images', A(O(b.visuals).images).length], ['sources', A(b.sources).length]].filter(function(x){ return x[1]; });
  main.appendChild(h('header', {class: 'hero'},
    h('div', {class: 'kicker'}, s.tab),
    h('h1', null, S(b.title) || s.title),
    S(b.one_liner) ? h('p', {class: 'lede'}, S(b.one_liner)) : null,
    (S(pc.verdict) || S(pc.note)) ? h('div', {class: 'premise'}, h('div', {class: 'h'}, 'Premise check', badge(pc.verdict)), S(pc.note) ? h('p', null, S(pc.note)) : null) : null,
    st.length ? h('div', {class: 'stats'}, st.map(function(x){ return h('span', null, h('b', null, x[1]), x[0]); })) : null));

  var secs = [];
  SECTIONS.forEach(function(def){
    var r;
    try { r = def[2](b); } catch(e) { console.warn('section ' + def[0] + ' failed', e); r = null; }
    if (r == null || (Array.isArray(r) && !r.length)) return;
    var body = r, count = null;
    if (Array.isArray(r) && r.length >= 2 && (typeof r[r.length - 1] === 'number' || typeof r[r.length - 1] === 'string' || r[r.length - 1] === null) && def[0] !== 'perception' && def[0] !== 'captions') {
      count = r[r.length - 1]; body = r.slice(0, -1);
    }
    var sec = h('section', {class: 'sec', id: 's-' + def[0]}, h('h2', null, def[1], count != null && count !== '' ? h('small', null, String(count)) : null), body);
    main.appendChild(sec);
    var btn = h('button', {type: 'button', onclick: function(){ jump(sec); }}, def[1]);
    navs.appendChild(btn);
    secs.push({el: sec, btn: btn});
  });

  var i = READY.indexOf(s), prev = READY[i - 1], next = READY[i + 1];
  main.appendChild(h('nav', {class: 'pn', 'aria-label': 'More ideas'},
    prev ? h('a', {href: '#/' + encodeURIComponent(prev.id), onclick: navReplace(prev.id)}, h('div', {class: 'l'}, 'Previous'), h('div', {class: 't'}, prev.title)) : null,
    next ? h('a', {href: '#/' + encodeURIComponent(next.id), class: 'nx', onclick: navReplace(next.id)}, h('div', {class: 'l'}, 'Next'), h('div', {class: 't'}, next.title)) : null));
  document.title = (S(b.title) || s.title) + ' · Content Bible';

  var current = null, ticking = false;
  function onScroll(){
    if (ticking) return; ticking = true;
    requestAnimationFrame(function(){
      ticking = false;
      var y = 120, act = secs[0];
      for (var k = 0; k < secs.length; k++) { if (secs[k].el.getBoundingClientRect().top <= y) act = secs[k]; else break; }
      if (window.innerHeight + window.scrollY >= document.documentElement.scrollHeight - 4 && secs.length) act = secs[secs.length - 1];
      if (act && act !== current) {
        if (current) current.btn.classList.remove('on');
        act.btn.classList.add('on'); current = act;
        var nb = act.btn, nl = nb.offsetLeft - navs.offsetLeft;
        navs.scrollLeft = nl - navs.clientWidth / 2 + nb.offsetWidth / 2;
      }
    });
  }
  if (spy) window.removeEventListener('scroll', spy);
  spy = onScroll; window.addEventListener('scroll', spy, {passive: true});
  onScroll();
}
function jump(sec){
  var top = (sec.firstChild || sec).getBoundingClientRect().top + window.scrollY - 64;
  var reduce = window.matchMedia && matchMedia('(prefers-reduced-motion: reduce)').matches;
  window.scrollTo({top: top, behavior: reduce ? 'auto' : 'smooth'});
}

/* ---------- lightbox ---------- */
var lbReturn = null;
function openLB(inner){
  lbReturn = document.activeElement;
  var x = h('button', {type: 'button', class: 'x', 'aria-label': 'Close', onclick: closeLB}, '×');
  lb.replaceChildren(x, inner); lb.hidden = false; document.body.classList.add('lock'); x.focus();
}
function closeLB(){
  if (lb.hidden) return false;
  lb.hidden = true; lb.replaceChildren(); document.body.classList.remove('lock');
  if (lbReturn && lbReturn.focus) try { lbReturn.focus({preventScroll: true}); } catch(e) {}
  return true;
}
lb.addEventListener('click', function(e){ if (e.target === lb) closeLB(); });
function openVideo(x){
  var id = S(x.id);
  var tall = /short/.test(S(x.kind).toLowerCase());
  var frame = h('div', {class: 'frame' + (tall ? ' tall' : '')}, h('iframe', {src: 'https://www.youtube-nocookie.com/embed/' + id + '?autoplay=1&rel=0', title: S(x.title) || 'YouTube video', allow: 'autoplay; encrypted-media; picture-in-picture; fullscreen', allowfullscreen: true, referrerpolicy: 'strict-origin-when-cross-origin'}));
  var views = num(x.views);
  openLB(h('div', {class: 'inner'}, frame, h('div', {class: 'cap2'},
    h('div', {class: 't'}, S(x.title), h('small', null, [S(x.channel), !isNaN(views) ? fmtNum(views) + ' views' : '', S(x.moment) ? 'Clip: ' + S(x.moment) : ''].filter(Boolean).join(' · '))),
    h('a', {class: 'btn', href: 'https://www.youtube.com/watch?v=' + id, target: '_blank', rel: 'noopener noreferrer'}, 'Open on YouTube'))));
}
function openImage(im){
  var img = h('img', {class: 'img', src: U(im.url), alt: S(im.caption), referrerpolicy: 'no-referrer'});
  openLB(h('div', {class: 'inner'}, img, h('div', {class: 'cap2'},
    h('div', {class: 't'}, S(im.caption), h('small', null, [S(im.credit), S(im.use) ? 'Use: ' + S(im.use) : ''].filter(Boolean).join(' · '))),
    U(im.page) ? h('a', {class: 'btn', href: U(im.page), target: '_blank', rel: 'noopener noreferrer'}, 'Source page') : null)));
}

/* ---------- routing ---------- */
var view = null, cameFromHome = false;
function parseHash(){ var m = location.hash.match(/^#\/(.+)$/); if (!m) return null; try { return decodeURIComponent(m[1]); } catch(e) { return null; } }
function route(){
  closeLB();
  var id = parseHash();
  if (id && BY_ID[id] && BY_ID[id].ready) {
    if (view === 'home') { homeY = window.scrollY; cameFromHome = true; }
    else if (view === null) cameFromHome = false;
    homeEl.hidden = true; ideaEl.hidden = false; view = 'idea';
    renderIdea(id); window.scrollTo(0, 0);
  } else {
    if (spy) { window.removeEventListener('scroll', spy); spy = null; }
    if (!homeBuilt) buildHome();
    ideaEl.hidden = true; ideaEl.replaceChildren(); homeEl.hidden = false;
    var was = view; view = 'home'; document.title = 'Content Bible';
    window.scrollTo(0, was ? homeY : 0);
    requestAnimationFrame(function(){ window.scrollTo(0, was ? homeY : 0); });
  }
}
function goBack(){ if (cameFromHome) history.back(); else location.hash = '#/'; }
function navReplace(id){ return function(e){ e.preventDefault(); location.replace('#/' + encodeURIComponent(id)); }; }
function step(d){
  var id = parseHash(), s = BY_ID[id]; if (!s) return;
  var i = READY.indexOf(s), t = READY[i + d]; if (t) location.replace('#/' + encodeURIComponent(t.id));
}
window.addEventListener('hashchange', route);
document.addEventListener('keydown', function(e){
  var tag = (e.target && e.target.tagName) || '', typing = /INPUT|TEXTAREA|SELECT/.test(tag) || (e.target && e.target.isContentEditable);
  if (e.key === 'Escape') {
    if (closeLB()) { e.preventDefault(); return; }
    if (typing) { e.target.blur(); return; }
    if (view === 'idea') { e.preventDefault(); goBack(); }
    return;
  }
  if (typing || e.metaKey || e.ctrlKey || e.altKey || !lb.hidden) return;
  if (e.key === '/') {
    e.preventDefault();
    if (view !== 'home') { location.hash = '#/'; route(); }
    var q = document.getElementById('q'); if (q) { q.focus(); q.select(); }
  } else if (view === 'idea' && e.key === 'ArrowLeft') { step(-1); }
  else if (view === 'idea' && e.key === 'ArrowRight') { step(1); }
});
route();
})();
"""

if __name__ == "__main__":
    main()
