# Draft script brief (read fully)

For each idea assigned to you, write ONE shoot-ready draft script for a 9:16 Instagram Reel, 45-60 seconds,
with SIX alternative hooks. The hook is the first 3 seconds of the video. Output one file per idea:
drafts/<id>.json. Do not edit anything in data/.

## Source of truth
The research bible data/<id>.json. Do not use outside knowledge or new web research. Every factual claim in
the script must already be in the bible's key_facts / numbers / timeline / premise_check with a source url.
Read it with python, section by section (the files are ~80 KB): premise_check, one_liner, backstory, key_facts,
numbers, timeline, perception (myths, what_nobody_is_saying), lenses, hooks, scripts, audience_talk.summary and
the top quotes, risks, gaps, and any extra top-level keys.
- Apply every correction in premise_check and gaps. If the sheet title is wrong or loose (wrong number, "finally",
  an unproven claim), the script uses the corrected version.
- Anything the bible marks estimate / unverified / reported / conflicting must be worded that way or left out.
- Follow the bible's risks section. Sensitive ideas (r11 June 4, i18 press freedom, i02 women drivers, i11 Rebel
  Kid, anything sub judice or about health) stay sober and fair: no sensational hook, both sides where contested.

## Craft
- Pick the single strongest lens for a 45-60s reel (say which and why). The bible already has 2 scripts; do not
  copy either. You may take the same lens as one of them only if you write a clearly better, tighter script.
- Language: plain spoken English an Indian creator would say to camera, short sentences, concrete nouns and numbers.
  Hindi/Hinglish words only where natural (names, catchphrases, quoted lines). Second person where it helps.
- Length: the full spoken script (recommended hook + body) is 115-150 words. Count them. Under 60 seconds at a
  natural pace. One idea per sentence. The last beat lands a payoff, then one comment-bait question.
- Hooks: 6 options, each speakable in 3 seconds (max 11 words), each a different type: stat, question, contrarian
  claim, story cold-open, visual/prop-led, and callout ("If you ... "). Each hook comes with the visual for those
  3 seconds and the on-screen text (max 6 words). No clickbait the body cannot pay off. Every hook must flow
  into body beat 1 without rewriting it; if one needs a different first line, give that line in `bridge`.
- Body: 5-8 beats after the hook with timecodes that add up, each with exact VO, the visual (name specific
  images/videos from the bible's visuals/videos where they fit: give the YouTube id or image caption), and text overlay.
- Read /Users/tejas.dua/.claude/skills/stop-slop/SKILL.md and apply it: no filler, no "not X, it's Y" contrasts,
  no rhetorical setups ("Here's the thing", "But here's the twist"), no em dashes, active voice, specific words.

## Output schema: drafts/<id>.json
{
 "id": "...",
 "working_title": "...",
 "lens": "which lens", "why_this_lens": "1-2 sentences",
 "length_sec": 55, "word_count": 138,
 "hooks": [ {"type": "stat|question|contrarian|story|visual|callout", "vo": "...", "visual": "...", "text_overlay": "...",
             "bridge": "only if body beat 1 must change, else empty", "why": "what makes someone stop scrolling"} ],
 "recommended_hook": 0,
 "body": [ {"t": "3-10s", "vo": "...", "visual": "...", "text_overlay": "..."} ],
 "full_vo": "recommended hook + all body VO as one block, ready for a teleprompter",
 "cta": "the closing question",
 "caption": "...",
 "fact_check": [ {"claim": "...", "source_url": "from the bible", "confidence": "solid | reported | estimate"} ],
 "shoot_notes": ["practical notes: what to record, what to screen-capture, what to recheck on posting day"]
}
Validate each file: python3 -c "import json;d=json.load(open('drafts/<id>.json'));print(d['id'],len(d['hooks']),len(d['full_vo'].split()))"
Final message: 1 line per idea: id, lens, word count, recommended hook.
