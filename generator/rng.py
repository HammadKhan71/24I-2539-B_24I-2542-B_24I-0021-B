"""
Deterministic, seeded random number generation for the LIFELINE generator.

All randomness in the dataset derives from the group seed ``s`` and the case
number ``k`` (Section 1 of the project statement: "All randomness comes from
s and the case number").  We build an independent, fully reproducible
``random.Random`` stream per case so that regenerating a single case never
depends on the order in which other cases were built.
"""

from __future__ import annotations

import random


def case_seed(group_seed: int, case_no: int, salt: int = 0) -> int:
    """Return a deterministic 63-bit seed for a given case and optional salt.

    ``salt`` lets a single case open several independent sub-streams (for
    example one for the road network and one for the radio log) while staying
    fully reproducible.
    """
    # A simple, stable mixing of the three integers.  We avoid Python's
    # ``hash`` (salted per interpreter run) so the stream is identical on
    # every machine and every run.
    h = (group_seed * 1_000_003) ^ (case_no * 2_654_435_761) ^ (salt * 40_503)
    h &= (1 << 63) - 1
    # One extra mixing round (splitmix64-style) for good bit diffusion.
    h = (h ^ (h >> 30)) * 0xBF58476D1CE4E5B9 & ((1 << 64) - 1)
    h = (h ^ (h >> 27)) * 0x94D049BB133111EB & ((1 << 64) - 1)
    h ^= h >> 31
    return h & ((1 << 63) - 1)


def make_rng(group_seed: int, case_no: int, salt: int = 0) -> random.Random:
    """Return a dedicated :class:`random.Random` for one case/sub-stream."""
    return random.Random(case_seed(group_seed, case_no, salt))
