# Camp Yeti growth notes

Research only -- this file has no effect on any running code. Written by the
weekly autonomous improvement agent (rotation Area 3: growth strategy) for
the human owner to read and act on. The agent that wrote this cannot message
other accounts, sign up for tools, or otherwise execute growth actions
itself -- everything below is "here's what I found," not "here's what I did."

Append-only, like IMPROVEMENT_LOG.md. Newest entry on top.

---

## 2026-11-23 -- first pass: hashtags, posting time, cross-promotion

### 1. Hashtags -- Instagram cut the cap to 5 in December 2025; we're already fine, with one loose end

Multiple outlets (Business Today, Social Media Today, betanews, Geo News,
citing Instagram's own @Creators account and Adam Mosseri) report that
Instagram began enforcing a **hard cap of 5 hashtags per post/Reel caption**
starting ~Dec 19, 2025, down from a 30-tag technical max. Mosseri's framing:
a few specific, relevant tags now outperform long generic lists, and the
platform is actively de-ranking hashtag-stuffed posts as spam-like.

**Where we already stand:** `camp_yeti_agent_system_prompt.md` tells the
model "no hashtag stuffing -- #CAMPYETI always, one or two theme tags max,"
and the actual prompt text in `camp_yeti_poster.py`'s `generate_post()`
(line ~282) says "#CAMPYETI plus at most one theme tag." Both are already
*well* under the new 5-tag cap, so no urgent fix -- this was accidentally
future-proofed.

**Loose end worth tidying (flagging for the next Area 2 / engagement run,
not fixing here since this run is research-only):** the system prompt doc
says "one or two" but the actual generation prompt in the code says "at
most one." They've drifted slightly out of sync. Worth deciding which is
right and making the other match -- it's a one-line copy fix either way,
not a strategy question.

**Actual recommendation, now that there's headroom up to 5:** keep
#CAMPYETI as the branded anchor, and consider using the *second* slot more
deliberately as a rotating niche-discovery tag (not just "one more generic
one") -- something searchable with moderate volume in the
character-comedy/drag-comedy space, swapped every few posts rather than
fixed. Multiple sources (Sendible, Sprout Social) recommend targeting tags
in roughly the 10K-200K post range -- big enough to have real search
traffic, small enough that a new Reel isn't buried instantly. Sprout Social
also recommends periodically auditing which tags are actually pulling
impressions (visible in Instagram's own post insights) and dropping ones
that aren't, rather than treating a hashtag list as fixed. I didn't have
IG Insights access to check which of our current tags do this, since this
environment has no live Meta credentials -- that check is for the owner or
a future run with real insight exports to do.

**Sources:**
- [Instagram limits hashtag usage to just 5 per Reel and post (Business Today)](https://www.businesstoday.in/technology/news/story/no-more-hashtag-stuffing-instagram-limits-hashtag-usage-to-just-5-per-reel-and-post-507444-2025-12-19)
- [Instagram implements new limits on hashtag use (Social Media Today)](https://www.socialmediatoday.com/news/instagram-implements-new-limits-on-hashtag-use/808309/)
- [Instagram puts a limit on hashtag usage (betanews)](https://betanews.com/article/instagram-puts-a-limit-on-hashtag-usage)
- [New Instagram update limits hashtags to curb manipulative visibility (Geo News)](https://www.geo.tv/latest/640515-new-instagram-update-limits-hashtags-to-curb-manipulative-visibility-find-out-per-post-limit)
- [Instagram Hashtag Strategy 2026: the 3-tier system](https://dev.to/fermainpariz/instagram-hashtag-strategy-2026-the-3-tier-system-that-still-drives-reach-2ihc)
- [Sprout Social: Instagram Reel hashtags guide](https://sproutsocial.com/insights/instagram-reel-hashtags/)

---

### 2. Posting time -- current schedule already lands in the right window; the alternating-gap cadence is the actual tension point

The Actions cron (`30 18 * * *` UTC, i.e. 18:30 UTC) is explicitly commented
in `camp_yeti_post.yml` as targeting "~6:30-7:30pm UK time depending on
BST/GMT." Research backs this up well:

- **Sprout Social's UK-specific data** (21.6M tracked engagements) shows
  sustained Instagram engagement peaking **Monday/Tuesday, 5pm-11pm UK
  time** -- our post time sits right inside that window.
- **Reels-specific sources** (Iconosquare, Sendible) independently converge
  on a 6pm-9pm evening peak for Reels specifically (as opposed to static
  posts), which is exactly our format.
- Global data (Brandwatch, older Sendible figures) disagrees and points to
  overnight/early-morning windows instead -- but those are global averages
  dominated by other time zones and don't override the UK-specific numbers
  above for a UK-timed account.

**So: no change recommended to the clock time.** The real finding is a
structural one: the account alternates 2-day/3-day gaps *regardless of day
of week* (`POSTING_GAP_DAYS = (2, 3)` in `camp_yeti_poster.py`), on purpose,
to avoid reading as mechanical. That means over time posts land on every
day of the week roughly evenly, including the UK data's weaker days
(mid-to-late week per Sprout, though its per-day read is internally a bit
inconsistent -- one line names Sunday as strongest, another names Thursday).

That's a real tradeoff, not a bug: the "less mechanical, builds suspense"
rationale in the existing code comments is a deliberate design choice made
by a previous run, and day-of-week optimization would mean reintroducing
exactly the fixed-rhythm predictability that choice was made to avoid. I'm
not recommending undoing it -- just flagging the tradeoff explicitly so the
owner can weigh "slightly better average timing" against "feels more
generated" with eyes open, rather than this being an invisible side effect
nobody chose on purpose.

**If the owner ever wants to split the difference:** the gap could stay
randomized/alternating but get nudged to avoid landing on the data's
weakest day(s) specifically (e.g. if the next gap would land on a
particularly low day, shift it by one day rather than skipping the
mechanism entirely). That's a real code change, not a notes item, so it's
left here as an idea for a future Area 1/2-adjacent run if the owner wants
it -- not implemented now, since this run is research-only per the Area 3
rotation.

**Sources:**
- [Best times to post on Instagram in 2026 (Sprout Social)](https://sproutsocial.com/best-times-to-post/instagram-media)
- [Best time to post on Instagram (Iconosquare)](https://www.iconosquare.com/best-time-to-post-on-instagram)
- [When is the best time to post on Instagram in 2026? (Sendible)](https://www.sendible.com/insights/when-is-the-best-time-to-post-on-instagram)

---

### 3. Cross-promotion -- the biggest free, concrete opportunity I found: the chat website isn't linked to the Instagram account anywhere I can see, and vice versa

I checked `camp-yeti-portal` (the separate FastAPI site + WhatsApp bot
repo). It has a live chat website (`static/index.html`) where people can
actually talk to Yeti in character, plus a WhatsApp bot integration. I
searched `static/index.html` for any mention of "instagram" or the handle
-- **there is none.** I have no way to check the live Instagram bio/link
from here (no social credentials in this environment), but between the two
repos there's no code-level evidence the two properties currently point at
each other at all.

This is the single most concrete, zero-cost growth lever I found this run:
**a visitor who finds the chat site has no prompt to follow @camp.yeti on
Instagram, and (as far as the repos show) an Instagram visitor isn't told
the chat site/WhatsApp bot exists.** Every other idea below is speculative;
this one is just "two things we already built aren't pointing at each
other yet."

**Concrete, free, zero-signup action items for the owner (not done by this
agent -- editing the live public-facing website/bio text felt like a call
for the owner to make deliberately rather than something to auto-ship
silently, and I can't verify the real IG bio/handle/link-in-bio setup from
here):**
1. Add a small "chat with Yeti" link/button on `camp-yeti-portal`'s
   `static/index.html` pointing at the Instagram profile.
2. Make sure the Instagram bio link points at the chat site (or a
   link-in-bio page listing both the chat site and WhatsApp).
3. Consider a recurring caption line or Story (owner- or
   `camp_yeti_replier.py`-driven, not a new system) along the lines of
   "DM getting ignored? She'll actually talk to you at camp-yeti-portal's
   URL" -- turns the DM-reply gap (Meta blocks IG DM auto-replies for
   UK/EU accounts, per the existing reply workflow's own comments) into a
   feature instead of a dead end, by redirecting real conversations to a
   channel that already works.

I'm flagging this as a candidate for a future run (or the owner directly)
to actually wire up -- it's small enough that a future Area 2 run could
ship the website-side link change itself under the existing "small,
reversible, free" rule, once the owner confirms the real bio URL/handle to
link to (which this agent doesn't have visibility into).

### Other cross-promotion ideas (more speculative, lower confidence)

- **Instagram Collab posts (native feature, free):** Sendible and others
  describe Collab posts as reaching the combined audience of all listed
  collaborators, and Buffer/Kontentino's 2026 guides both frame "content
  trade" collabs (cross-promotion with no payment) as a real, current
  option. One secondhand-reported Mosseri Q&A claims collab-post reach
  doesn't get penalized even when the partner account is smaller. Fit for
  Camp Yeti specifically: she's a wholly fictional character, so collabing
  with *other* fictional-character/meme/comedy accounts (not real drag
  performers or any real public figure, per the Hard No's) sidesteps the
  "no impersonating real people" rule entirely -- a joint bit with another
  character account is two characters interacting, not an endorsement of
  or by a real person. This needs an actual human to find and approach
  candidate accounts, which is explicitly outside what this agent can do
  (no reaching out to other accounts) -- noted here as an idea for the
  owner, not something I attempted.
- **Audience quality over partner size:** both Buffer and Kontentino
  independently note that a smaller, high-engagement, niche-matched partner
  beats a bigger low-engagement one for collabs -- relevant if the owner is
  ever choosing between a big generic meme account and a smaller
  character-comedy account to approach.
- Could not find solid 2025/26 sourcing specifically on "duet"/remix-style
  cross-promotion mechanics for Reels (as opposed to static Collab posts) --
  a gap in what I could verify this run, not a dead end; worth another look
  next growth-strategy pass if the owner wants that avenue explored further.

**Sources:**
- [How to Use Instagram Collab Posts (+ 8 ideas) (Buffer)](https://buffer.com/resources/instagram-collab-post/)
- [Guide to Instagram Collaborative Posts (Sendible)](https://www.sendible.com/insights/guide-to-instagram-collaborative-posts?hs_amp=true)
- [Instagram Collab Posts Guide (Kontentino)](https://www.kontentino.com/sv/blogg/instagram-collab-posts-guide/)

---

### Summary / what needs the owner's call

1. **Nothing urgent to fix.** Current hashtag usage (well under the new
   5-cap) and posting time (inside the UK evening peak window) both already
   check out against current research.
2. **Owner decision point:** whether the deliberately-random posting cadence
   (point 2 above) is worth nudging to dodge the data's weaker days, given
   that doing so trades away some of the "doesn't feel mechanical" quality
   it was built for.
3. **Owner decision point / easy win:** link the Instagram account and the
   `camp-yeti-portal` chat site/WhatsApp bot to each other (point 3) --
   needs the owner to confirm the actual live bio URL/handle since this
   agent can't see Instagram's live state, but the code change itself would
   be trivial and free once that's confirmed.
4. **Owner decision point, longer-horizon:** whether to pursue Collab-post
   cross-promotion with other fictional-character/comedy accounts -- needs
   a human to actually find and message candidate accounts, which this
   agent cannot do.

**Next growth-strategy run (Area 3, three rotations from now) should pick
up:** the "duet/remix cross-promotion" research gap noted above, and
circle back to check whether the owner acted on any of the decision points
here -- if the website/IG cross-link shipped, look at engagement delta; if
not, no need to re-research it, just re-flag it.
