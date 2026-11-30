"""
PROTOTYPE -- real AI-generated video as a candidate replacement for the
local bounce/blink/zoom animation in build_animated_video()
(camp_yeti_poster.py).

STATUS: not wired in as the live default. camp_yeti_poster.py only reaches
this module when CAMP_YETI_AI_VIDEO_PROVIDER is set in the environment --
it isn't set anywhere in this repo (not in the Actions workflow, not in any
committed config), so the live posting pipeline is completely unaffected by
this file existing. Turning it on costs real per-video money and requires a
paid API account; this code does not sign up for one or spend anything on
its own. See IMPROVEMENT_LOG.md for the full cost writeup and exactly what
a human needs to do to activate it.

Why this instead of the current pipeline: the hand-animated version is real
video (ffmpeg + beat-synced motion), but it's always the same flat character
cutout bouncing in place -- no camera-aware parallax, no secondary motion
(fur/fabric sway, hand gestures), no scene depth. An image-to-video model
given the exact composited frame (character + text + background, as
produced by _build_scene in camp_yeti_poster.py) can add that motion while
keeping the *same* reference artwork, so the character design the account
is built around doesn't change.

Researched options (Nov 2026 -- sourced from third-party pricing blogs that
disagree with each other; confirm against each vendor's own pricing page
before paying anything):

  * Runway Gen-4 Turbo (image-to-video)   ~$0.05/sec  -- implemented below
  * Kling 3.0 / O1                        ~$0.08-0.17/sec -- vendor claims
    strong character consistency, but priced noticeably higher
  * Google Veo 3.1 Lite                   ~$0.03/sec (720p, video-only)
  * MiniMax Hailuo 02                     ~$0.017-0.045/sec -- cheapest found,
    but no independent read on character-consistency quality
  * ByteDance Seedance 2.0 Fast           ~$0.022-0.09/sec depending on route

Runway Gen-4 Turbo is prototyped here because it has the most stable,
well-documented API among this list and a plain image+text-prompt -> video
call. Swapping providers later means swapping _call_runway() below, not
anything in camp_yeti_poster.py -- build_ai_video_clip() is the only
function the caller depends on.

Known limitation: Gen-4 Turbo caps a single generation at 10 seconds, short
of this account's 16s reel target. `build_ai_video_clip` now chains clips to
cover the gap: it generates a first ~10s clip from the still frame, pulls
the last frame of that clip, feeds it back in as the reference image for a
second generation (with a "continue the exact same motion" prompt so the
two clips don't visibly jump), and concatenates the results before muxing
in music. Capped at 3 chained clips (30s) as a sanity ceiling; this
account's actual call only ever needs 2 (10s + 6s trimmed) to hit the 16s
`TARGET_REEL_DURATION_SECONDS` default.

2026-11-30 field-name re-check: a Runway API field-name search this run
(this environment still can't reach docs.dev.runwayml.com directly -- DNS
for that host and for runwayml.com is outside this session's allowed
network, so this is still indirect, not a live call) turned up Runway's own
getting-started guide text being quoted by several third-party doc sites,
and it uses the same `promptImage` / `promptText` / `ratio` / `duration`
field names for its *current* flagship model (gen4.5, shipped ~Feb 2026)
that this file already uses for gen4_turbo -- the field schema is shared
across the model family, not something `gen4_turbo`-specific that might
have rotted. Multiple independent sources also now confirm
`"832:1104"` (the portrait ratio this file requests) is a real enum value
for gen4_turbo's image-to-video endpoint, and that gen4_turbo only accepts
5 or 10 as `duration`. Confidence in this file's request shape is
meaningfully higher than the last run's "researched but unverified" note --
but still not a substitute for a live test call before spending real money.

Also worth the next run's attention: gen4_turbo is now Runway's *previous*
generation (Help Center pages serving its docs carry a "this covers an
older generation of Runway models" banner) -- gen4.5 is current, reportedly
priced around 12 credits/sec, and per multiple third-party sources is
capped at the same 10s-per-call limit gen4_turbo has, so the chaining
approach below would still be needed even after an upgrade to gen4.5. Not
switched to gen4.5 here since its exact credit->USD conversion and full
field list aren't independently confirmed yet -- gen4_turbo is the safer
prototype target for now.
"""

import base64
import os
import subprocess
import tempfile
import time
from pathlib import Path

import requests

RUNWAY_API_KEY = os.environ.get("RUNWAY_API_KEY")  # intentionally unset by default
RUNWAY_API_BASE = "https://api.dev.runwayml.com/v1"
RUNWAY_API_VERSION = "2024-11-06"  # verify against current docs before activating

# gen4_turbo only accepts fixed aspect ratios -- none is an exact match for
# this account's 1080x1350 (4:5) feed/reel canvas, so we generate at the
# closest supported portrait ratio and letterbox/pad back to 4:5 afterward
# (see build_ai_video_clip's ffmpeg mux step).
RUNWAY_RATIO = "832:1104"

# gen4_turbo caps a single generation at 10s; chain up to this many clips
# (each continuing from the last frame of the one before) to cover longer
# targets. 3 is a sanity ceiling -- this account's 16s reel default only
# ever needs 2.
MAX_CHAIN_CLIPS = 3

CONTINUATION_SUFFIX = (
    " Continue the exact same motion seamlessly from this frame -- no new "
    "elements, no scene change, no camera cut."
)


def _image_to_data_uri(image_path: Path) -> str:
    suffix = image_path.suffix.lstrip(".").lower() or "jpeg"
    mime = "image/jpeg" if suffix in ("jpg", "jpeg") else f"image/{suffix}"
    data = base64.b64encode(image_path.read_bytes()).decode("ascii")
    return f"data:{mime};base64,{data}"


def _call_runway(image_path: Path, motion_prompt: str, duration_seconds: int,
                  poll_interval: int = 5, timeout: int = 300) -> str:
    """Submits a Gen-4 Turbo image-to-video job and polls until it finishes.
    Returns the generated video's download URL. Raises on any failure --
    callers are expected to fall back to the local animation pipeline."""
    if not RUNWAY_API_KEY:
        raise RuntimeError(
            "RUNWAY_API_KEY is not set -- AI video generation is not configured. "
            "See IMPROVEMENT_LOG.md for what activating this would involve."
        )
    # gen4_turbo only accepts 5 or 10 as duration. Round UP (not to nearest)
    # when in doubt: a chained clip that's a little too long just gets
    # trimmed for free in build_ai_video_clip's final mux step, but one
    # that's too short leaves the final reel short of its target with no
    # way to get those seconds back.
    duration = 10 if duration_seconds > 5 else 5
    headers = {
        "Authorization": f"Bearer {RUNWAY_API_KEY}",
        "X-Runway-Version": RUNWAY_API_VERSION,
        "Content-Type": "application/json",
    }
    body = {
        "model": "gen4_turbo",
        "promptImage": _image_to_data_uri(image_path),
        "promptText": motion_prompt,
        "ratio": RUNWAY_RATIO,
        "duration": duration,
    }
    resp = requests.post(f"{RUNWAY_API_BASE}/image_to_video", headers=headers, json=body, timeout=30)
    resp.raise_for_status()
    task_id = resp.json()["id"]

    deadline = time.monotonic() + timeout
    while time.monotonic() < deadline:
        time.sleep(poll_interval)
        poll = requests.get(f"{RUNWAY_API_BASE}/tasks/{task_id}", headers=headers, timeout=30)
        poll.raise_for_status()
        data = poll.json()
        status = data.get("status")
        if status == "SUCCEEDED":
            return data["output"][0]
        if status in ("FAILED", "CANCELLED"):
            raise RuntimeError(f"Runway generation {status.lower()}: {data.get('failure', data)}")
    raise TimeoutError(f"Runway generation for task {task_id} did not finish within {timeout}s")


def _download(url: str, out_path: Path) -> Path:
    out_path.write_bytes(requests.get(url, timeout=60).content)
    return out_path


def _extract_last_frame(video_path: Path, out_path: Path) -> Path:
    """Grabs the last frame of video_path as a still image, to feed back in
    as the next chained clip's reference image."""
    subprocess.run(
        ["ffmpeg", "-y", "-sseof", "-1", "-i", str(video_path), "-update", "1", "-q:v", "2", str(out_path)],
        check=True, capture_output=True,
    )
    return out_path


def _concat_videos(clip_paths: list, out_path: Path) -> Path:
    """Concatenates silent video clips end-to-end via the ffmpeg concat
    filter (re-encodes, so it tolerates minor codec/timestamp differences
    between separately-generated Runway clips -- the concat *demuxer*'s
    stream copy is pickier about that)."""
    if len(clip_paths) == 1:
        return clip_paths[0]
    inputs = []
    for p in clip_paths:
        inputs += ["-i", str(p)]
    n = len(clip_paths)
    filter_inputs = "".join(f"[{i}:v]" for i in range(n))
    filter_complex = f"{filter_inputs}concat=n={n}:v=1:a=0[outv]"
    subprocess.run(
        [
            "ffmpeg", "-y", *inputs,
            "-filter_complex", filter_complex,
            "-map", "[outv]",
            "-c:v", "libx264", "-pix_fmt", "yuv420p",
            str(out_path),
        ],
        check=True, capture_output=True,
    )
    return out_path


def build_ai_video_clip(still_frame_path: Path, motion_prompt: str, music_path: Path,
                         duration_seconds: int, video_width: int, video_height: int) -> Path:
    """End-to-end: AI-animates still_frame_path, chaining additional clips
    (each continuing from the last frame of the one before) if
    duration_seconds exceeds gen4_turbo's single-call 10s cap, downloads and
    concatenates the (silent) result, pads it to (video_width,
    video_height), and muxes in music_path as audio, trimmed to
    duration_seconds. Returns the final mp4 path. Raises on any failure
    (missing key, API error, network issue, ffmpeg failure) -- the caller in
    camp_yeti_poster.py catches this and falls back to the local
    hand-animated pipeline, so a broken or unconfigured AI backend never
    blocks a post."""
    work_dir = Path(tempfile.mkdtemp(prefix="camp-yeti-ai-"))

    first_seconds = min(duration_seconds, 10)
    video_url = _call_runway(still_frame_path, motion_prompt, first_seconds)
    clip_paths = [_download(video_url, work_dir / "clip_0.mp4")]

    remaining = duration_seconds - first_seconds
    clip_index = 1
    while remaining > 0.5 and clip_index < MAX_CHAIN_CLIPS:
        last_frame_path = work_dir / f"frame_{clip_index}.jpg"
        _extract_last_frame(clip_paths[-1], last_frame_path)
        next_seconds = min(remaining, 10)
        video_url = _call_runway(last_frame_path, motion_prompt + CONTINUATION_SUFFIX, next_seconds)
        clip_paths.append(_download(video_url, work_dir / f"clip_{clip_index}.mp4"))
        remaining -= next_seconds
        clip_index += 1

    combined_path = _concat_videos(clip_paths, work_dir / "combined.mp4")

    out_path = work_dir / "ai_final.mp4"
    pad_filter = (
        f"scale={video_width}:{video_height}:force_original_aspect_ratio=decrease,"
        f"pad={video_width}:{video_height}:(ow-iw)/2:(oh-ih)/2"
    )
    subprocess.run(
        [
            "ffmpeg", "-y",
            "-i", str(combined_path),
            "-i", str(music_path),
            "-filter:v", pad_filter,
            "-map", "0:v", "-map", "1:a",
            "-t", str(duration_seconds),
            "-c:v", "libx264", "-pix_fmt", "yuv420p",
            "-c:a", "aac", "-shortest",
            str(out_path),
        ],
        check=True, capture_output=True,
    )
    return out_path
