"""Short spoken feedback after each rep. Every line has a recorded clip (tools/make_voice_clips.py), so it plays
instantly and always sounds the same; the wording rotates so it does not feel repetitive.

  p = Praise()
  log.info(">>> %s", p.after_rep(hit=True, clean=True))
"""
from __future__ import annotations

PRAISE = (
    "Great reach! Hands back to your lap",
    "Well done! Hands back to your lap",
    "Nice one - you're doing great. Hands back to your lap",
    "Good touch - keep it up! Hands back to your lap",
    "Excellent! Hands back to your lap",
    "That's it - lovely reach! Hands back to your lap",
)
STREAK = {
    3: "Three in a row - brilliant! Hands back to your lap",
    5: "Five in a row - fantastic! Hands back to your lap",
    10: "Ten in a row - amazing work! Hands back to your lap",
}
LEAN_TOUCH = "You touched it - next time keep your back against the chair. Hands back to your lap"
MISS = "Nice try - hands back to your lap"


class Praise:
    """Picks the line after a rep: praise only for a clean touch (touched without leaning)."""

    def __init__(self) -> None:
        self._next = 0
        self.streak = 0

    def after_rep(self, hit: bool, clean: bool) -> str:
        if not hit:
            self.streak = 0
            return MISS
        if not clean:
            self.streak = 0
            return LEAN_TOUCH
        self.streak += 1
        if self.streak in STREAK:
            return STREAK[self.streak]
        line = PRAISE[self._next % len(PRAISE)]
        self._next += 1
        return line


def is_clean(hit: bool, trunk_shift_m: float, gate_m: float) -> bool:
    """A touch counts as clean when the trunk stayed within the gate (an unknown shift is not held against it)."""
    return bool(hit) and not (trunk_shift_m == trunk_shift_m and trunk_shift_m > gate_m)
