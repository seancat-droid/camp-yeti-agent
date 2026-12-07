"""
Shared escalation reporting for Camp Yeti's automation scripts.

Previously each script's notify_owner() only did print(), which only shows
up in a GitHub Actions run log -- not somewhere the owner would actually
see it day to day. This appends a timestamped entry to ESCALATIONS.md
instead (in addition to still printing, so Action logs are unaffected),
following the same "write to a local file, let the calling workflow commit
it back" pattern already used for handled_comments.json/posting_state.json.

No network calls, no secrets, no new dependencies.
"""

import datetime
from pathlib import Path

ESCALATIONS_PATH = Path(__file__).parent / "ESCALATIONS.md"

_HEADER = (
    "# Camp Yeti escalations\n\n"
    "Append-only log of things the automation scripts flagged for the "
    "human owner to look at -- failures, skipped comments/DMs, anything "
    "that needed a judgment call the scripts won't make themselves. "
    "Newest entries at the bottom. Safe to delete lines once you've read "
    "and handled them.\n\n"
)


def notify_owner(message: str, source: str = ""):
    """Report something that needs the owner's attention.

    `source` is a short tag (e.g. "poster", "replier", "dm_replier") so
    ESCALATIONS.md shows which script raised it.
    """
    tag = f"[{source}] " if source else ""
    print(f"[ESCALATION] {tag}{message}")

    timestamp = datetime.datetime.now(datetime.timezone.utc).strftime("%Y-%m-%d %H:%M UTC")
    if not ESCALATIONS_PATH.exists():
        ESCALATIONS_PATH.write_text(_HEADER)
    with ESCALATIONS_PATH.open("a") as f:
        f.write(f"- **{timestamp}** {tag}{message}\n")
