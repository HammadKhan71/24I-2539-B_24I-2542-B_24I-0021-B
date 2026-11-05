"""
Static configuration for the LIFELINE dataset: tiers, ranges and the list of
sheets.  All values come straight from Section 3 of the project statement.
"""

from __future__ import annotations

# ---------------------------------------------------------------------------
# Tier assignment (Section 1)
#   cases 00..19 -> S, 20..39 -> M, 40..45 -> L, 46..49 -> X
#   Tier X uses the ranges of tier L unless a trap says otherwise.
# ---------------------------------------------------------------------------

def tier_of(case_no: int) -> str:
    if case_no <= 19:
        return "S"
    if case_no <= 39:
        return "M"
    if case_no <= 45:
        return "L"
    return "X"


def scenario_of(case_no: int) -> int:
    """Case study number, (k mod 6) + 1.  Only meaningful for k = 0..45;
    for the trap cases (46..49) the statement fixes the study explicitly,
    but the ``scenario`` column still records (case_no mod 6)+1 per the
    ``cases`` sheet rule ``scenario = (case_no mod 6) + 1``."""
    return (case_no % 6) + 1


# Ranges by tier (Section 3, "Ranges by tier").  Tier X == tier L.
# Each entry is (low, high) inclusive.
RANGES = {
    "crates":        {"S": (8, 20),   "M": (40, 200),    "L": (500, 1500)},
    "locations":     {"S": (6, 12),   "M": (30, 150),    "L": (500, 2000)},
    # roads: V-1 .. 3V for every tier (handled specially)
    "waves":         {"S": (2, 5),    "M": (2, 5),       "L": (2, 5)},
    "radio_log":     {"S": (200, 500),"M": (2000, 10000),"L": (20000, 100000)},
    "report_len":    {"S": (10, 30),  "M": (30, 150),    "L": (200, 1000)},
    "windows":       {"S": (8, 20),   "M": (50, 300),    "L": (1000, 3000)},
    "alarms":        {"S": (10, 40),  "M": (200, 1000),  "L": (2000, 5000)},
    "sites":         {"S": (5, 9),    "M": (10, 16),     "L": (200, 500)},
    "pipeline":      {"S": (4, 8),    "M": (15, 60),     "L": (100, 300)},
    "drum":          {"S": (5, 14),   "M": (40, 200),    "L": (500, 2000)},
    "sensor_nodes":  {"S": (6, 14),   "M": (20, 40),     "L": (100, 400)},
    "safety_vars":   {"S": (6, 15),   "M": (20, 50),     "L": (20, 50)},
    "rations":       {"S": (8, 20),   "M": (24, 40),     "L": (50, 100)},
}


def rng_tier(tier: str) -> str:
    """Map tier X to L for range lookups."""
    return "L" if tier == "X" else tier


def rrange(name: str, tier: str) -> tuple[int, int]:
    return RANGES[name][rng_tier(tier)]


# Radio alphabet: A-Z, 0-9, underscore, hyphen = 38 symbols (Section 3).
ALPHABET = [chr(c) for c in range(ord("A"), ord("Z") + 1)] + \
           [chr(c) for c in range(ord("0"), ord("9") + 1)] + ["_", "-"]
assert len(ALPHABET) == 38, len(ALPHABET)

MAX_CELL = 10_000  # radio log: one cell holds at most 10,000 symbols

# Pattern lengths for radio_patterns (Section 3): exactly six, these lengths.
PATTERN_LENGTHS = [2, 4, 8, 12, 20, 40]

# The 20 sheets, in order (Section 3).  Each entry is (name, [columns]).
SHEETS = [
    ("cases", ["case_id", "group_seed", "case_no", "tier", "scenario",
               "capacity", "target_0", "target_1", "target_2", "edit_bound",
               "tour_length", "sensor_nodes", "sensor_k", "safety_vars",
               "rations_target"]),
    ("crates", ["case_id", "crate_id", "cat", "weight", "value", "expiry",
                "serial"]),
    ("locations", ["case_id", "loc_id", "type", "penalty"]),
    ("roads", ["case_id", "road_no", "u", "v", "minutes", "cable"]),
    ("waves", ["case_id", "wave_no", "road_no"]),
    ("radio_log", ["case_id", "part", "text"]),
    ("radio_patterns", ["case_id", "pattern_no", "pattern", "count"]),
    ("radio_reports", ["case_id", "report_a", "report_b"]),
    ("windows", ["case_id", "window_id", "start", "finish", "value"]),
    ("incidents", ["case_id", "alarm_id", "tick", "priority"]),
    ("sites", ["case_id", "site_no", "x", "y"]),
    ("tour", ["case_id", "step", "site_no"]),
    ("pipeline_dims", ["case_id", "idx", "dim"]),
    ("drum_prices", ["case_id", "length", "price"]),
    ("sensor_edges", ["case_id", "u", "v"]),
    ("sensor_cover", ["case_id", "node"]),
    ("safety_rules", ["case_id", "rule_no", "lit_1", "lit_2", "lit_3"]),
    ("safety_planted", ["case_id", "switch", "value"]),
    ("rations", ["case_id", "item", "value", "planted"]),
    ("claims", ["case_id", "cargo_opt", "window_count_opt",
                "window_value_opt", "drum_opt", "tour_opt", "cover_min"]),
]

SHEET_NAMES = [name for name, _ in SHEETS]


def case_id(group_seed: int, case_no: int) -> str:
    """case_id of case k is 's-kk' (k as two digits).  Example: 17-07."""
    return f"{group_seed}-{case_no:02d}"
