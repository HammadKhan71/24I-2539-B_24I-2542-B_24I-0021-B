"""
Workbook loader for the validator.

Reads cases.xlsx into a plain in-memory structure grouped by case_id.  The
loader does not interpret or trust anything beyond cell values and headers;
all semantic checks live in validate.py.
"""

from __future__ import annotations

from collections import defaultdict

from openpyxl import load_workbook


# The expected 20 sheets and their exact headers (Section 3).  Kept here (not
# imported from the generator) so the validator stands on its own.
EXPECTED_SHEETS = [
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

EXPECTED_ORDER = [name for name, _ in EXPECTED_SHEETS]


class Loaded:
    """Container for a parsed workbook."""

    def __init__(self):
        self.sheet_order = []          # list of sheet titles in file order
        self.headers = {}              # sheet -> list[str] header row
        self.rows = {}                 # sheet -> list[list] data rows (as read)
        self.by_case = {}              # sheet -> {case_id: [dict rows]}
        self.structural_errors = []    # errors found while loading


def _as_int(v):
    if v is None:
        return None
    if isinstance(v, bool):
        return int(v)
    if isinstance(v, int):
        return v
    if isinstance(v, float) and v.is_integer():
        return int(v)
    s = str(v).strip()
    try:
        return int(s)
    except ValueError:
        return None


def load(path):
    wb = load_workbook(path, read_only=True, data_only=True)
    ld = Loaded()
    ld.sheet_order = list(wb.sheetnames)

    expected_cols = {name: cols for name, cols in EXPECTED_SHEETS}

    for title in wb.sheetnames:
        ws = wb[title]
        it = ws.iter_rows(values_only=True)
        try:
            header = list(next(it))
        except StopIteration:
            header = []
        header = [None if h is None else str(h) for h in header]
        ld.headers[title] = header
        data = []
        for raw in it:
            row = list(raw)
            # drop fully empty rows (openpyxl may yield trailing Nones)
            if all(c is None for c in row):
                continue
            data.append(row)
        ld.rows[title] = data

    # Build by_case structures for the sheets we recognise.
    for title in ld.sheet_order:
        cols = expected_cols.get(title)
        if cols is None:
            continue
        header = ld.headers.get(title, [])
        if header != cols:
            # headers wrong; record and skip structured parse
            continue
        grouped = defaultdict(list)
        for row in ld.rows[title]:
            d = {}
            for i, col in enumerate(cols):
                d[col] = row[i] if i < len(row) else None
            cid = d.get("case_id")
            cid = None if cid is None else str(cid)
            grouped[cid].append(d)
        ld.by_case[title] = dict(grouped)

    wb.close()
    return ld
