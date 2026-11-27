"""
validation_layer.py — LIFELINE Phase 2

Schema and semantic validation of CaseData objects.
Runs independent checks without trusting any stored fields.
Raises or returns structured ValidationResult objects.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import List, Optional

from .data_loader import CaseData


@dataclass
class ValidationResult:
    case_id: str
    passed: bool
    errors: List[str] = field(default_factory=list)
    warnings: List[str] = field(default_factory=list)

    def __str__(self):
        status = "PASS" if self.passed else "FAIL"
        lines = [f"{self.case_id}: {status}"]
        for e in self.errors:
            lines.append(f"  ERROR: {e}")
        for w in self.warnings:
            lines.append(f"  WARN:  {w}")
        return "\n".join(lines)


def validate_case(case: CaseData) -> ValidationResult:
    """
    Validate a single CaseData object.

    Checks performed:
    - Structural: non-empty essential lists, ID uniqueness, type validity
    - Semantic: capacity > 0, crate weights > 0, road connectivity,
      wave road_no references exist, window ordering, incident tick ordering,
      sensor cover validity
    """
    cid = case.header.case_id
    errors: List[str] = []
    warnings: List[str] = []

    def err(msg):
        errors.append(msg)

    def warn(msg):
        warnings.append(msg)

    # --- header ---
    h = case.header
    if h.tier not in ("S", "M", "L", "X"):
        err(f"Invalid tier '{h.tier}'")
    if h.scenario not in range(1, 7):
        err(f"Invalid scenario {h.scenario}")
    if h.capacity < 1:
        err(f"capacity must be >= 1, got {h.capacity}")

    # --- crates ---
    if not case.crates:
        err("No crates found")
    seen_serials = set()
    for c in case.crates:
        if c.weight < 1 or c.weight > 20:
            err(f"Crate {c.crate_id}: weight {c.weight} out of [1,20]")
        if c.value < 10 or c.value > 100:
            err(f"Crate {c.crate_id}: value {c.value} out of [10,100]")
        if c.expiry < 0 or c.expiry > 999:
            err(f"Crate {c.crate_id}: expiry {c.expiry} out of [0,999]")
        if c.cat not in range(5):
            err(f"Crate {c.crate_id}: cat {c.cat} not in 0..4")
        if c.serial in seen_serials:
            err(f"Duplicate serial {c.serial}")
        seen_serials.add(c.serial)

    # --- locations ---
    if not case.locations:
        err("No locations found")
    V = len(case.locations)
    loc_ids = {loc.loc_id for loc in case.locations}
    valid_types = {"D", "S", "H", "J"}
    hq_count = sum(1 for loc in case.locations if loc.type == "D")
    if hq_count != 1:
        err(f"Expected exactly 1 HQ (type D), found {hq_count}")
    for loc in case.locations:
        if loc.type not in valid_types:
            err(f"Location {loc.loc_id}: invalid type '{loc.type}'")
        if loc.penalty not in (0, 1, 2, 4, 6):
            err(f"Location {loc.loc_id}: penalty {loc.penalty} not in {{0,1,2,4,6}}")

    # --- roads ---
    road_nos = {r.road_no for r in case.roads}
    for r in case.roads:
        if r.u not in loc_ids or r.v not in loc_ids:
            err(f"Road {r.road_no}: node out of range")
        if r.u == r.v:
            err(f"Road {r.road_no}: self-loop")
        if r.minutes < 1 or r.minutes > 60:
            err(f"Road {r.road_no}: minutes {r.minutes} out of [1,60]")
        if r.cable < 1 or r.cable > 100:
            err(f"Road {r.road_no}: cable {r.cable} out of [1,100]")

    # Connectivity check (all roads)
    if case.roads:
        if not _is_connected(V, [(r.u, r.v) for r in case.roads]):
            err("Road network is not connected")

    # --- waves ---
    for w in case.waves:
        if w.road_no not in road_nos:
            err(f"Wave {w.wave_no}: references non-existent road_no {w.road_no}")

    # --- radio log ---
    if not case.radio_log:
        err("Radio log is empty")

    # --- radio patterns ---
    if len(case.radio_patterns) != 6:
        err(f"Expected 6 radio patterns, found {len(case.radio_patterns)}")

    # --- windows ---
    if not case.windows:
        err("No rescue windows found")
    for w in case.windows:
        if w.start < 0 or w.finish > 1440:
            err(f"Window {w.window_id}: [{w.start},{w.finish}] out of [0,1440]")
        if w.finish <= w.start:
            err(f"Window {w.window_id}: finish <= start")
        if w.value < 1 or w.value > 100:
            err(f"Window {w.window_id}: value {w.value} out of [1,100]")

    # --- incidents ---
    if not case.incidents:
        err("No incidents found")
    ticks = [inc.tick for inc in sorted(case.incidents, key=lambda x: x.alarm_id)]
    if ticks != sorted(ticks):
        err("Incident ticks are not non-decreasing by alarm_id")
    for inc in case.incidents:
        if inc.priority < 1 or inc.priority > 10:
            err(f"Incident {inc.alarm_id}: priority {inc.priority} out of [1,10]")

    # --- sites + tour ---
    if not case.sites:
        err("No sites found")
    if not case.tour:
        err("No tour found")
    if len(case.tour) != len(case.sites):
        err(f"Tour has {len(case.tour)} steps but {len(case.sites)} sites")
    tour_site_nos = {t.site_no for t in case.tour}
    all_site_nos = {s.site_no for s in case.sites}
    if tour_site_nos != all_site_nos:
        err("Tour does not visit every site exactly once")

    # --- pipeline dims ---
    if not case.pipeline_dims:
        err("Pipeline dims empty")

    # --- drum prices ---
    if not case.drum_prices:
        err("Drum prices empty")

    # --- sensor edges + cover ---
    if not case.sensor_edges:
        warn("No sensor edges (empty graph?)")
    # Verify planted cover is a valid vertex cover
    cover_set = set(case.sensor_cover)
    for (u, v) in case.sensor_edges:
        if u not in cover_set and v not in cover_set:
            err(f"Sensor edge ({u},{v}) not covered by planted sensor_cover")

    # --- safety rules + planted ---
    if not case.safety_rules:
        err("No safety rules found")
    if not case.safety_planted:
        err("No safety planted assignment found")

    # Verify planted assignment satisfies all rules
    assign = {sa.switch: sa.value for sa in case.safety_planted}
    for rule in case.safety_rules:
        satisfied = False
        for lit in (rule.lit_1, rule.lit_2, rule.lit_3):
            sw = abs(lit)
            val = assign.get(sw, 0)
            if (lit > 0 and val == 1) or (lit < 0 and val == 0):
                satisfied = True
                break
        if not satisfied:
            err(f"Safety rule {rule.rule_no} not satisfied by planted assignment")

    # --- rations ---
    if not case.rations:
        err("No ration items found")
    planted_sum = sum(r.value for r in case.rations if r.planted == 1)
    if planted_sum != h.rations_target:
        err(f"Planted ration sum {planted_sum} != rations_target {h.rations_target}")

    # --- claims (tier S only) ---
    if h.tier == "S" and case.claims is None:
        warn("Tier-S case has no claims row")

    return ValidationResult(
        case_id=cid,
        passed=len(errors) == 0,
        errors=errors,
        warnings=warnings,
    )


def validate_all(cases: List[CaseData], verbose: bool = True) -> List[ValidationResult]:
    """Validate all cases and return results."""
    results = []
    for case in cases:
        r = validate_case(case)
        results.append(r)
        if verbose:
            print(str(r))
    n_pass = sum(1 for r in results if r.passed)
    if verbose:
        print(f"\nValidation: {n_pass}/{len(results)} cases passed.")
    return results


# ---------------------------------------------------------------------------
# Graph helpers
# ---------------------------------------------------------------------------

def _is_connected(V: int, edges: List) -> bool:
    if V <= 1:
        return True
    adj = [[] for _ in range(V)]
    for u, v in edges:
        if 0 <= u < V and 0 <= v < V:
            adj[u].append(v)
            adj[v].append(u)
    seen = [False] * V
    seen[0] = True
    stack = [0]
    count = 1
    while stack:
        x = stack.pop()
        for y in adj[x]:
            if not seen[y]:
                seen[y] = True
                count += 1
                stack.append(y)
    return count == V
