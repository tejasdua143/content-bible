# Content Bible: research brief (read fully before starting)

You are building ONE "content bible" for ONE Instagram Reel idea (9:16 vertical, 30-90s) for an Indian creator
(Hinglish/English audience, infotainment + cricket). The creator will skim the bible to decide what to make and how.
Today is December 2026. Many topics involve 2025-2026 events that are newer than your training data: SEARCH, do not
answer from memory. If the idea's premise turns out to be wrong or outdated, say so plainly in `premise_check`.

## Tools (run from /Users/tejas.dua/projects/content-bible)
- WebSearch (load via ToolSearch "select:WebSearch" if not loaded) and WebFetch for articles. Run many searches.
- `python3 tools/yt.py search "query" 10`   real YouTube videos (id, title, channel, views, duration)
- `python3 tools/yt.py shorts "query" 10`   Shorts / vertical references
- `python3 tools/yt.py comments VIDEO_ID 40` top comments (REAL audience voice; use heavily)
- `python3 tools/yt.py info VIDEO_ID`        upload date, description
- `python3 tools/img.py commons "query" 12` Wikimedia Commons images (hotlinkable `thumb` url + license + credit)
- `python3 tools/img.py wiki "Article title"` images on a Wikipedia article
- `python3 tools/img.py check URL...`       verify any URL returns 200 before citing it
- Reddit: try WebSearch with "reddit" + topic, or `curl -s -A "Mozilla/5.0" "https://www.reddit.com/search.json?q=...&limit=15"`
  and `https://www.reddit.com/r/<sub>/comments/<id>.json`. If blocked, move on; YouTube comments are the fallback.

## Hard rules
1. NOTHING FABRICATED. Every video id must come from yt.py output. Every image url must come from img.py or be
   verified with `img.py check`. Every quote must be copied from a real comment/post/article with its url.
   Every fact needs a source url you actually opened or that appeared in search results.
2. Audience quotes stay verbatim (Hinglish, typos and all). Drop usernames of private individuals; keep platform + url.
3. Numbers: give the exact figure, date and source. Flag conflicting figures instead of picking silently.
4. Sensitive topics (deaths, court cases, press freedom, gender): add concrete `risks` and present both sides.
5. No em dashes anywhere in your text. Plain, specific sentences. No filler.
6. Volume targets are MINIMUMS. Go past them when the material exists. If you fall short, say why in `gaps`.

## Output: write ONE JSON file to data/<id>.json (valid JSON, UTF-8). Schema:
{
 "id": "...", "tab": "...", "title": "<idea exactly as given>",
 "one_liner": "the sharpest single-sentence version of this reel",
 "premise_check": {"verdict": "holds | partly holds | shaky | outdated", "note": "what is true, what is not, what changed recently"},
 "backstory": "400-700 words. The full story a creator needs to know cold. Use \n\n between paragraphs.",
 "key_facts": [ {"fact": "...", "source": "publication", "url": "...", "date": "YYYY-MM or YYYY"} ],          // 15+
 "numbers": [ {"value": "₹16,600 cr", "label": "what it measures", "context": "comparison that makes it land", "url": "..."} ], // 8+
 "timeline": [ {"date": "...", "event": "..."} ],                                                             // 8+ where the topic has a history
 "people": [ {"name": "...", "role": "...", "why_matters": "..."} ],
 "audience_talk": {
   "summary": "150-250 words: what real people are saying, what they argue about, what they find funny or annoying",
   "themes": [ {"theme": "...", "share": "dominant | common | niche", "what_they_say": "...",
                "quotes": [ {"text": "verbatim", "platform": "YouTube | Reddit | X | Instagram | Quora", "likes": 123, "url": "..."} ] } ], // 5+ themes, 20+ quotes total
   "questions_people_ask": ["..."],                                                                           // 8+ real recurring questions
   "search_and_trend_notes": "what spikes, when, any memes or running jokes"
 },
 "perception": {
   "mainstream_view": "what the average person believes",
   "camps": [ {"name": "...", "believes": "...", "who": "..."} ],                                              // 3+
   "myths": [ {"myth": "...", "reality": "...", "url": "..."} ],                                               // 3+
   "what_nobody_is_saying": ["under-covered angles = your whitespace"]                                        // 4+
 },
 "lenses": [ {"name": "short label", "angle": "the argument this version makes", "hook": "first line spoken, under 12 words",
              "structure": "3-5 beat arc", "emotion": "curiosity | pride | outrage | nostalgia | humour | awe ...",
              "why_it_could_work": "...", "risk": "...", "fit": "talking head | b-roll VO | screen recording | data graphic | skit | green screen"} ], // 8+ truly different lenses
 "hooks": [ {"line": "...", "type": "question | stat | contrarian | story | visual"} ],                        // 15+
 "scripts": [ {"lens": "which lens", "length_sec": 60,
               "beats": [ {"t": "0-3s", "vo": "exact words", "visual": "what is on screen", "text_overlay": "..."} ] } ], // 2 full scripts on different lenses
 "visuals": {
   "direction": "overall look: colour, pace, typography, reference style",
   "images": [ {"url": "direct image url", "page": "source page", "caption": "what it shows", "credit": "author + license", "use": "where in the reel"} ], // 20+ verified
   "shot_list": [ {"shot": "...", "how": "stock | shoot yourself | screen record | archive | AI generate", "note": "..."} ],  // 15+
   "graphics": [ {"idea": "chart / map / comparison / text card", "data": "exact numbers to show"} ],          // 6+
   "image_searches": [ {"label": "...", "query": "exact Google Images / Getty / Pinterest query"} ],           // 12+
   "ai_image_prompts": ["ready-to-paste prompts for 9:16 generated visuals"],                                  // 5+
   "sound": ["music mood, specific trending-audio types, sfx ideas"]
 },
 "videos": [ {"id": "YouTube id", "title": "exact title", "channel": "...", "views": 0, "duration_s": 0,
              "kind": "source footage | explainer | interview | news | style reference | short | podcast clip | documentary",
              "why": "what to take from it", "moment": "timestamp or segment worth clipping, if you know it"} ],  // 30+ real ids, mix long form and shorts
 "creator_refs": [ {"name": "creator or channel", "platform": "...", "url": "...", "steal": "the specific technique to borrow"} ], // 6+
 "format_ideas": [ {"format": "...", "how": "..."} ],                                                          // 5+ e.g. series, carousel companion, part 2
 "captions_and_cta": {"captions": ["3 options"], "comment_bait": ["3 questions that trigger replies"], "hashtags": ["10-15"]},
 "risks": [ {"risk": "legal / factual / backlash / copyright", "mitigation": "..."} ],
 "sources": [ {"title": "...", "url": "...", "publisher": "..."} ],                                            // 15+
 "gaps": "what you could not find or verify"
}

## How to work
1. Search the news + background first (10+ searches). Fetch the 5-8 best articles and read them.
2. Run 8+ different yt.py searches (topic, people, Hindi phrasing, shorts, podcasts, news). Pull comments from the
   5-8 most relevant/viewed videos. That is your audience voice. Add Reddit/X/Quora where reachable.
3. Run 8+ img.py searches for people, places, objects, logos, archive photos. Verify extra image urls with check.
4. Think like a creator: lenses must be genuinely different arguments, not the same reel reworded.
5. Write the JSON. Validate it: `python3 -c "import json;d=json.load(open('data/<id>.json'));print({k:(len(v) if hasattr(v,'__len__') else v) for k,v in d.items()})"`
6. Your final message: 5 lines max. File path, counts (facts/quotes/images/videos), premise verdict, biggest gap.

## Rate-limit note (added)
Other agents share this machine's IP. Run ONE yt.py command at a time, never in parallel or in the background.
If `comments` returns [] (YouTube bot check), wait 45s (`python3 -c "import time;time.sleep(45)"`) and retry up to
3 times, then try a different video. Do not finish while any background command of yours is still running.
