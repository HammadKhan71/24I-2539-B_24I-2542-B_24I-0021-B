"""
data_loader.py — LIFELINE Phase 2

Loads cases.xlsx (produced by Phase 1) into structured Python objects.
Groups data by case_id and returns typed CaseData objects.
"""

from __future__ import annotations

import os
from collections import defaultdict
from dataclasses import dataclass, field
from typing import List, Dict, Optional, Tuple

try:
    from openpyxl import load_workbook
except ImportError:
    raise ImportError("openpyxl is required: pip install openpyxl")


# ---------------------------------------------------------------------------
# Data-class definitions
# ---------------------------------------------------------------------------

@dataclass
class CaseHeader:
    case_id: str
    group_seed: int
    case_no: int
    tier: str
    scenario: int
    capacity: int
    target_0: int
    target_1: int
    target_2: int
    edit_bound: int
    tour_length: int
    sensor_nodes: int
    sensor_k: int
    safety_vars: int
    rations_target: int


@dataclass
class Crate:
    crate_id: int
    cat: int
    weight: int
    value: int
    expiry: int
    serial: int


@dataclass
class Location:
    loc_id: int
    type: str
    penalty: int


@dataclass
class Road:
    road_no: int
    u: int
    v: int
    minutes: int
    cable: int


@dataclass
class Wave:
    wave_no: int
    road_no: int


@dataclass
class RadioPattern:
    pattern_no: int
    pattern: str
    count: int


@dataclass
class Window:
    window_id: int
    start: int
    finish: int
    value: int


@dataclass
class Incident:
    alarm_id: int
    tick: int
    priority: int


@dataclass
class Site:
    site_no: int
    x: int
    y: int


@dataclass
class TourStep:
    step: int
    site_no: int


@dataclass
class SafetyRule:
    rule_no: int
    lit_1: int
    lit_2: int
    lit_3: int


@dataclass
class SafetyAssignment:
    switch: int
    value: int


@dataclass
class RationItem:
    item: int
    value: int
    planted: int


@dataclass
class Claims:
    cargo_opt: Optional[int]
    window_count_opt: Optional[int]
    window_value_opt: Optional[int]
    drum_opt: Optional[int]
    tour_opt: Optional[int]
    cover_min: Optional[int]


@dataclass
class CaseData:
    header: CaseHeader
    crates: List[Crate] = field(default_factory=list)
    locations: List[Location] = field(default_factory=list)
    roads: List[Road] = field(default_factory=list)
    waves: List[Wave] = field(default_factory=list)
    radio_log: List[str] = field(default_factory=list)       # ordered parts
    radio_patterns: List[RadioPattern] = field(default_factory=list)
    radio_reports: Tuple[str, str] = ("", "")
    windows: List[Window] = field(default_factory=list)
    incidents: List[Incident] = field(default_factory=list)
    sites: List[Site] = field(default_factory=list)
    tour: List[TourStep] = field(default_factory=list)
    pipeline_dims: List[int] = field(default_factory=list)
    drum_prices: Dict[int, int] = field(default_factory=dict)  # length -> price
    sensor_edges: List[Tuple[int, int]] = field(default_factory=list)
    sensor_cover: List[int] = field(default_factory=list)
    safety_rules: List[SafetyRule] = field(default_factory=list)
    safety_planted: List[SafetyAssignment] = field(default_factory=list)
    rations: List[RationItem] = field(default_factory=list)
    claims: Optional[Claims] = None

    # Derived conveniences
    @property
    def radio_text(self) -> str:
        """Reconstruct full radio log from ordered parts."""
        return "".join(self.radio_log)

    @property
    def closed_road_nos(self) -> set:
        """Set of road_no values closed by any wave."""
        return {w.road_no for w in self.waves}

    @property
    def open_roads(self) -> List[Road]:
        """Roads not closed by any wave."""
        closed = self.closed_road_nos
        return [r for r in self.roads if r.road_no not in closed]

    @property
    def num_locations(self) -> int:
        return len(self.locations)

    @property
    def targets(self) -> List[int]:
        return [self.header.target_0, self.header.target_1, self.header.target_2]


# ---------------------------------------------------------------------------
# Loader
# ---------------------------------------------------------------------------

def _int(v):
    if v is None:
        return None
    if isinstance(v, bool):
        return int(v)
    if isinstance(v, int):
        return v
    if isinstance(v, float) and v == int(v):
        return int(v)
    try:
        return int(str(v).strip())
    except (ValueError, AttributeError):
        return None


def _str(v):
    return "" if v is None else str(v).strip()


def load_cases(path: str) -> List[CaseData]:
    """
    Load cases.xlsx and return a list of CaseData objects, one per case_id,
    sorted by case_no.

    Parameters
    ----------
    path : str
        Path to cases.xlsx (Phase 1 output).

    Returns
    -------
    list of CaseData
    """
    if not os.path.exists(path):
        raise FileNotFoundError(f"Dataset file not found: {path}")

    wb = load_workbook(path, read_only=True, data_only=True)
    sheets = {title: _read_sheet(wb[title]) for title in wb.sheetnames}
    wb.close()

    # Build CaseHeader objects
    headers: Dict[str, CaseHeader] = {}
    for row in sheets.get("cases", []):
        cid = _str(row.get("case_id"))
        if not cid:
            continue
        headers[cid] = CaseHeader(
            case_id=cid,
            group_seed=_int(row.get("group_seed")) or 0,
            case_no=_int(row.get("case_no")) or 0,
            tier=_str(row.get("tier")),
            scenario=_int(row.get("scenario")) or 1,
            capacity=_int(row.get("capacity")) or 1,
            target_0=_int(row.get("target_0")) or 0,
            target_1=_int(row.get("target_1")) or 0,
            target_2=_int(row.get("target_2")) or 0,
            edit_bound=_int(row.get("edit_bound")) or 0,
            tour_length=_int(row.get("tour_length")) or 0,
            sensor_nodes=_int(row.get("sensor_nodes")) or 0,
            sensor_k=_int(row.get("sensor_k")) or 0,
            safety_vars=_int(row.get("safety_vars")) or 0,
            rations_target=_int(row.get("rations_target")) or 0,
        )

    # Initialise CaseData objects
    cases: Dict[str, CaseData] = {cid: CaseData(header=h) for cid, h in headers.items()}

    # Crates
    for row in sheets.get("crates", []):
        cid = _str(row.get("case_id"))
        if cid in cases:
            cases[cid].crates.append(Crate(
                crate_id=_int(row.get("crate_id")) or 0,
                cat=_int(row.get("cat")) or 0,
                weight=_int(row.get("weight")) or 1,
                value=_int(row.get("value")) or 0,
                expiry=_int(row.get("expiry")) or 999,
                serial=_int(row.get("serial")) or 0,
            ))

    # Locations
    for row in sheets.get("locations", []):
        cid = _str(row.get("case_id"))
        if cid in cases:
            cases[cid].locations.append(Location(
                loc_id=_int(row.get("loc_id")) or 0,
                type=_str(row.get("type")),
                penalty=_int(row.get("penalty")) or 0,
            ))

    # Roads
    for row in sheets.get("roads", []):
        cid = _str(row.get("case_id"))
        if cid in cases:
            cases[cid].roads.append(Road(
                road_no=_int(row.get("road_no")) or 0,
                u=_int(row.get("u")) or 0,
                v=_int(row.get("v")) or 0,
                minutes=_int(row.get("minutes")) or 1,
                cable=_int(row.get("cable")) or 1,
            ))

    # Waves
    for row in sheets.get("waves", []):
        cid = _str(row.get("case_id"))
        if cid in cases:
            cases[cid].waves.append(Wave(
                wave_no=_int(row.get("wave_no")) or 0,
                road_no=_int(row.get("road_no")) or 0,
            ))

    # Radio log — collect parts in order
    radio_parts: Dict[str, Dict[int, str]] = defaultdict(dict)
    for row in sheets.get("radio_log", []):
        cid = _str(row.get("case_id"))
        part = _int(row.get("part")) or 1
        text = _str(row.get("text"))
        radio_parts[cid][part] = text
    for cid, parts in radio_parts.items():
        if cid in cases:
            cases[cid].radio_log = [parts[p] for p in sorted(parts)]

    # Radio patterns
    for row in sheets.get("radio_patterns", []):
        cid = _str(row.get("case_id"))
        if cid in cases:
            cases[cid].radio_patterns.append(RadioPattern(
                pattern_no=_int(row.get("pattern_no")) or 0,
                pattern=_str(row.get("pattern")),
                count=_int(row.get("count")) or 0,
            ))

    # Radio reports
    for row in sheets.get("radio_reports", []):
        cid = _str(row.get("case_id"))
        if cid in cases:
            cases[cid].radio_reports = (_str(row.get("report_a")),
                                        _str(row.get("report_b")))

    # Windows
    for row in sheets.get("windows", []):
        cid = _str(row.get("case_id"))
        if cid in cases:
            cases[cid].windows.append(Window(
                window_id=_int(row.get("window_id")) or 0,
                start=_int(row.get("start")) or 0,
                finish=_int(row.get("finish")) or 0,
                value=_int(row.get("value")) or 0,
            ))

    # Incidents
    for row in sheets.get("incidents", []):
        cid = _str(row.get("case_id"))
        if cid in cases:
            cases[cid].incidents.append(Incident(
                alarm_id=_int(row.get("alarm_id")) or 0,
                tick=_int(row.get("tick")) or 0,
                priority=_int(row.get("priority")) or 0,
            ))

    # Sites
    for row in sheets.get("sites", []):
        cid = _str(row.get("case_id"))
        if cid in cases:
            cases[cid].sites.append(Site(
                site_no=_int(row.get("site_no")) or 0,
                x=_int(row.get("x")) or 0,
                y=_int(row.get("y")) or 0,
            ))

    # Tour
    for row in sheets.get("tour", []):
        cid = _str(row.get("case_id"))
        if cid in cases:
            cases[cid].tour.append(TourStep(
                step=_int(row.get("step")) or 0,
                site_no=_int(row.get("site_no")) or 0,
            ))

    # Pipeline dims — stored as ordered list by idx
    pipeline_raw: Dict[str, Dict[int, int]] = defaultdict(dict)
    for row in sheets.get("pipeline_dims", []):
        cid = _str(row.get("case_id"))
        idx = _int(row.get("idx")) or 0
        dim = _int(row.get("dim")) or 1
        pipeline_raw[cid][idx] = dim
    for cid, dims in pipeline_raw.items():
        if cid in cases:
            cases[cid].pipeline_dims = [dims[i] for i in sorted(dims)]

    # Drum prices
    for row in sheets.get("drum_prices", []):
        cid = _str(row.get("case_id"))
        if cid in cases:
            length = _int(row.get("length")) or 1
            price = _int(row.get("price")) or 0
            cases[cid].drum_prices[length] = price

    # Sensor edges
    for row in sheets.get("sensor_edges", []):
        cid = _str(row.get("case_id"))
        if cid in cases:
            u = _int(row.get("u")) or 0
            v = _int(row.get("v")) or 0
            cases[cid].sensor_edges.append((u, v))

    # Sensor cover
    for row in sheets.get("sensor_cover", []):
        cid = _str(row.get("case_id"))
        if cid in cases:
            cases[cid].sensor_cover.append(_int(row.get("node")) or 0)

    # Safety rules
    for row in sheets.get("safety_rules", []):
        cid = _str(row.get("case_id"))
        if cid in cases:
            cases[cid].safety_rules.append(SafetyRule(
                rule_no=_int(row.get("rule_no")) or 0,
                lit_1=_int(row.get("lit_1")) or 0,
                lit_2=_int(row.get("lit_2")) or 0,
                lit_3=_int(row.get("lit_3")) or 0,
            ))

    # Safety planted
    for row in sheets.get("safety_planted", []):
        cid = _str(row.get("case_id"))
        if cid in cases:
            cases[cid].safety_planted.append(SafetyAssignment(
                switch=_int(row.get("switch")) or 0,
                value=_int(row.get("value")) or 0,
            ))

    # Rations
    for row in sheets.get("rations", []):
        cid = _str(row.get("case_id"))
        if cid in cases:
            cases[cid].rations.append(RationItem(
                item=_int(row.get("item")) or 0,
                value=_int(row.get("value")) or 0,
                planted=_int(row.get("planted")) or 0,
            ))

    # Claims (tier S only)
    for row in sheets.get("claims", []):
        cid = _str(row.get("case_id"))
        if cid in cases:
            cases[cid].claims = Claims(
                cargo_opt=_int(row.get("cargo_opt")),
                window_count_opt=_int(row.get("window_count_opt")),
                window_value_opt=_int(row.get("window_value_opt")),
                drum_opt=_int(row.get("drum_opt")),
                tour_opt=_int(row.get("tour_opt")),
                cover_min=_int(row.get("cover_min")),
            )

    # Return sorted by case_no
    return sorted(cases.values(), key=lambda c: c.header.case_no)


def _read_sheet(ws) -> List[Dict]:
    it = ws.iter_rows(values_only=True)
    try:
        header = [None if h is None else str(h) for h in next(it)]
    except StopIteration:
        return []
    rows = []
    for raw in it:
        if all(c is None for c in raw):
            continue
        rows.append({header[i]: raw[i] for i in range(len(header))})
    return rows
