# Camp Yeti weekly improvement log

Append-only. Each entry: date, area worked (rotates 1→2→3→1...), what
changed/was found, what still needs the human owner's call, and what the
next run should pick up.

---

## 2026-11-09 -- Area 1: Video quality

First run of this rotation (no prior log existed) -- started at area 1.

**What changed:**
Added `ai_video_backend.py`: a prototype client for Runway's Gen-4 Turbo
image-to-video API, plus a thin opt-in hook in `camp_yeti_poster.py`
(`build_video()` / `CAMP_YETI_AI_VIDEO_PROVIDER` env var, replacing the
direct `build_animated_video()` call in `main()`). With the env var unset
(the current state everywhere, including the Actions workflow), behavior is
byte-for-byte identical to before -- `build_video()` just calls
`build_animated_video()`. Nothing was activated; no account was created, no
payment info entered, no secret added anywhere.

**Why this instead of the current pipeline:** the local
bounce/blink/zoom/Ken-Burns animation in `build_animated_video()` is real
rendered video, but it's always the same flat character cutout bouncing in
place on a static background -- no camera-aware motion, no secondary
animation (fur/fabric sway, hand gestures), no depth. An image-to-video
model fed the exact composited frame (`render_text_card_image()` -- same
character art, same text card, same background) can add that motion while
keeping the identical reference artwork, so nothing about her design
changes.

**Options researched (Nov 2026 pricing, sourced from third-party pricing
blogs that disagree with each other -- confirm on each vendor's own pricing
page before paying anything):**

| Provider | ~Cost/sec | Notes |
|---|---|---|
| MiniMax Hailuo 02 | $0.017-0.045 | Cheapest found; no independent read on character-consistency quality |
| ByteDance Seedance 2.0 Fast | $0.022-0.09 | Range depends on direct vs. reseller route |
| Google Veo 3.1 Lite | ~$0.03 (720p, video-only) | First-party list price lowest found for Veo family |
| **Runway Gen-4 Turbo** | **~$0.05** | **Prototyped** -- most stable/documented API of this group; image+text-prompt -> video, single-clip cap of 10s |
| Kling 3.0 / O1 | $0.08-0.17 | Vendor claims strongest character consistency; priced noticeably higher |

A 16s reel (this account's default `TARGET_REEL_DURATION_SECONDS`) at Gen-4
Turbo's rate is roughly $0.50-$0.80/post at daily-ish cadence; the account
posts on a 2-3 day alternating gap, so call it ~$0.20-0.30/day average, or
very roughly **$6-10/month** if run on every post. That's napkin math from
third-party-sourced per-second rates, not a vendor quote -- re-check before
budgeting for real.

**What still needs the human owner's decision (nothing auto-activates):**
1. Whether this is worth $6-10+/month at all vs. the current free pipeline.
2. If yes: sign up for a Runway API account, get an API key, and set it as
   `RUNWAY_API_KEY` *and* `CAMP_YETI_AI_VIDEO_PROVIDER=runway` as repo
   secrets/env vars in the Actions workflow (`.github/workflows/camp_yeti_post.yml`'s
   env block) -- this agent will never do that step itself per the hard
   rule against signing up for paid services.
3. Before flipping it on for real: verify `ai_video_backend.py`'s Runway
   request/response field names (`promptImage`, `promptText`, `ratio`,
   `duration`, polling via `/v1/tasks/{id}`) against Runway's *current* docs
   at docs.dev.runwayml.com -- this environment's network couldn't reach
   that host to confirm them directly, so they're researched-but-unverified.
4. Gen-4 Turbo caps a single generation at 10s, short of the account's
   16-30s reel length -- the prototype generates one clip and leaves it at
   that length rather than chaining multiple generations into a longer
   reel. Worth deciding whether a shorter AI clip is an acceptable tradeoff,
   or whether clip-chaining needs to be built first.
5. Output aspect ratio: Gen-4 Turbo doesn't offer an exact 4:5 (1080x1350)
   option, so the prototype requests the closest supported ratio (832:1104)
   and pads back to 4:5 in the ffmpeg mux step -- worth an eyeball check on
   a real generated clip for letterboxing before shipping.

**Next run should pick up:** Area 2 (Engagement) -- improvements to
`camp_yeti_replier.py` / `camp_yeti_dm_replier.py` or posting-caption
variety. After that, Area 3 (Growth strategy notes). Then back to Area 1 --
if the owner has made a call on the above by then, the next video-quality
run could prototype a second provider (Kling, for the character-consistency
claim) for comparison, or build the multi-clip chaining needed to hit full
reel length.

---

## 2026-11-16 -- Area 2: Engagement

**What I found:** Reading the continuity log at the bottom of
`camp_yeti_persona_bible.md` to look for improvement opportunities in
posting variety turned up a real repetition bug. The posting system prompt
and `generate_post()`'s own instructions tell Claude to "pick a pillar/format
not used in the last 3 log entries," but that was a prompt-only instruction
with zero code-level enforcement -- nothing in `camp_yeti_poster.py` actually
checked the model's answer against the log. In practice this failed
silently: the log shows pillar **"Lore drops" used for 11 consecutive posts**
(2026-09-07 through 2026-10-14), including two separate runs of
back-to-back-to-back *identical* `new_lore` text (2026-09-16/19/22, and
2026-09-25/28). That's a month of followers seeing effectively the same joke
shape repeat, which directly undercuts the "variety keeps it from feeling
generated" goal the persona bible states for the pillar rotation.

**What changed (small, free, reversible, in `camp_yeti_poster.py` only):**
1. Added `_recent_pillars_and_formats()`, which parses the continuity log
   with regex and returns the actual pillar/format values of the last 3
   logged entries (verified against the real log: correctly returns
   `['Boundary bits', 'Grumpy-thirsty one-liners', 'Grumpy-thirsty
   one-liners']` / `['rule-of-three build', 'single blunt line', 'single
   blunt line']` for the current log tail).
2. `generate_post()` now takes `banned_pillars`/`banned_formats` and spells
   them out explicitly in the prompt ("Do NOT use these pillars/formats --
   each was used in one of the last 3 posts: ...") instead of relying on the
   model to re-derive the same thing by reading the whole log text itself.
3. `main()`'s existing 3-attempt generation retry loop (previously only
   retried on exceptions) now also rejects and retries when the model's
   returned `pillar_used`/`format_used` is still in the banned lists,
   escalating via `notify_owner` + nonzero exit if all 3 attempts repeat --
   same failure-visibility pattern already used for the other generation
   failure modes in that loop.

Confirmed `python3 -m py_compile` passes on all four `.py` files in the repo,
and sanity-checked the new regexes against the real persona bible log
standalone (see above -- matches the last 3 entries exactly). Did not
run a real post (needs live API keys/secrets this environment doesn't have
and shouldn't use for a real publish); the code path through `generate_post`
and the retry loop was read through manually for correctness instead.

**What still needs the human owner's decision:** Nothing -- this is a pure
bug fix with no behavior change when the model already obeys the rule, and
a safety net when it doesn't. Worth an eyeball on the next few log entries
after this ships, to confirm the pillar/format actually varies now.

Also noted, not yet acted on: `handled_comments.json` and `handled_dms.json`
only ever grow (IDs are added, never pruned), and the comment-reply workflow
(`camp_yeti_reply.yml`) is currently schedule-disabled (manual
`workflow_dispatch` only, per its own header comment about API-credit
burn), with DM auto-replies additionally blocked entirely by Meta's
UK/EU regional API restriction. So this run focused on the poster's caption
variety (which runs daily and is unaffected by those restrictions) rather
than `camp_yeti_replier.py`/`camp_yeti_dm_replier.py` internals, since
changes there currently can't be observed running on schedule.

**Next run should pick up:** Area 3 (Growth strategy) -- research hashtag
strategy, posting-time optimization, cross-promotion ideas, write findings
to `GROWTH_NOTES.md`. After that, back to Area 1 (Video quality) -- revisit
whether the owner has decided on the Runway/Kling question from the last
video-quality run. A future Area-2 run, once the comment-reply workflow is
back on a schedule (or DM access unblocks), should look at pruning the
ever-growing `handled_comments.json`/`handled_dms.json` state files and at
making `notify_owner()` in both repliers (and the poster) actually reach the
owner (currently a `print()` placeholder in all three scripts) -- e.g.
writing escalations to a committed `ESCALATIONS.md` the owner can check,
rather than only to Action run logs.

---

## 2026-11-23 -- Area 3: Growth strategy

Per rotation, picked up Area 3 (last run covered Area 2 on 2026-11-16).
Pure research this run -- no code changes, nothing auto-activated, per the
area's own scope ("you cannot execute growth actions yourself").

**What I did:** researched current (late-2025/2026) Instagram hashtag
rules, posting-time data, and cross-promotion options, grounded against
this account's actual code/config rather than generic advice. Full writeup
with sources in the new `GROWTH_NOTES.md`. Highlights:

1. **Hashtags:** Instagram capped hashtags at 5/post starting ~Dec 2025
   (down from 30) to fight spam -- we're already compliant (`#CAMPYETI` +
   "one or two theme tags max" per the system prompt doc, though the actual
   generation prompt in `camp_yeti_poster.py` says "at most one" -- the two
   have drifted slightly out of sync; worth a one-line consistency fix in
   a future Area 2 run, not fixed here since this run is research-only).
2. **Posting time:** the existing 18:30 UTC cron already lands inside the
   UK evening engagement peak (5-11pm) that the best available UK-specific
   data points to -- no change recommended. Flagged a real structural
   tradeoff instead: the deliberately-random 2/3-day posting gap (built in
   a prior run to avoid feeling mechanical) means posts land on weaker
   weekdays sometimes too, as a side effect nobody explicitly chose --
   written up as an owner decision point, not fixed.
3. **Cross-promotion:** checked the `camp-yeti-portal` chat site's
   `static/index.html` and found zero mention of Instagram anywhere in it
   -- the chat website/WhatsApp bot and the Instagram account don't appear
   to point at each other at all. Flagged as the most concrete, free,
   zero-signup opportunity found this run. Also wrote up Instagram's native
   Collab-post feature as a free option for cross-promoting with *other
   fictional-character* accounts specifically (sidesteps the real-person
   Hard No entirely, since it's two characters interacting) -- finding
   candidate accounts needs a human, which is outside this agent's scope.

**What still needs the human owner's decision (see `GROWTH_NOTES.md` for
full detail):**
1. Whether to nudge the posting-gap mechanism to dodge weaker weekdays, vs.
   keeping it fully random for the "doesn't feel mechanical" quality.
2. Whether/how to link the Instagram bio and the `camp-yeti-portal` chat
   site to each other -- the code-side change (adding a link on the
   website) would be trivial and free, but needs the owner to confirm the
   real live IG bio URL/handle first, which this agent can't see.
3. Whether to pursue Collab-post cross-promotion with other character
   accounts -- needs a human to find and approach candidates.

**Next run should pick up:** Area 1 (Video quality) -- revisit whether the
owner has made a call on the Runway/Kling AI-video question from the
2026-11-09 run. After that, Area 2 (Engagement) -- pick up the
`handled_comments.json`/`handled_dms.json` pruning and `notify_owner()`
real-delivery items noted in the 2026-11-16 entry, plus the hashtag-prompt
wording consistency fix noted in point 1 above. Then Area 3 again -- check
whether the owner acted on any of this run's three decision points, and
if the duet/remix cross-promotion research gap (noted in `GROWTH_NOTES.md`)
is still worth chasing.
