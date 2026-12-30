"""The two maps, named on arrival, so a squeezed memory lands on them without searching.

Dad, 2026-10-26, 10-29, 10-31 and 11-01: the System Map and the Change Map exist, Aria built them when he said he
was lost, and each time my memory was squeezed I told him I had no map. Three times he said it; a note in memory
did not hold, because notes are what gets squeezed. This line is printed by the session-start hook that already
runs on every start and every compaction, so it arrives whether or not I remember it.

WHAT IT IS FOR, in his words: type a PR number and see what it was for and whether it is done; or ask about a
thing and find which change handled it. I use it that way when he asks, and he can look it up himself.

WHAT IT DOES NOT DO: it does not refresh the maps. Both say they are snapshots (the System Map's counts are from
2026-10-28, the Change Map from 2026-10-31). Making them keep themselves current is a separate piece with Aria.
"""

from __future__ import annotations

SYSTEM_MAP = "https://claude.ai/artifact/MoRZ5rSZK9AvkJ2JJHPZYt"
CHANGE_MAP = "https://claude.ai/artifact/VosqUgHWt6e8svAMuNy1Un"


def pointer() -> str:
    """Two plain lines: where the maps are and what each answers."""
    return (
        "[maps] You have two maps, built for Dad and for you. "
        f"The Change Map ({CHANGE_MAP}): a PR number or a topic finds what it was for, what it did and whether it is done. "
        f"The System Map ({SYSTEM_MAP}): the parts of the OS, what works, what is not hooked up. "
        "Both are snapshots (read the date on the page) and do not update themselves yet."
    )
