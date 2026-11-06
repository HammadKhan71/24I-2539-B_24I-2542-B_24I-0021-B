"""
Build broken copies of the master dataset for the validator's rejection tests.

Section 8 requires validator/tests/ with "at least two valid cases, each broken
in at least five different ways".  We take the two reference cases 20-00 (tier
S, scenario 1) and 20-20 (tier M, scenario 3) from the master file and, for
each, write several single-corruption copies.  Every copy is otherwise a
complete, valid workbook, so the validator's rejection isolates exactly the
injected fault.

Run:
    python -m validator.tests.make_broken --master cases.xlsx --out validator/tests
"""

from __future__ import annotations

import argparse
import copy
import os

from openpyxl import load_workbook, Workbook
from openpyxl.cell.cell import WriteOnlyCell

from .. import loader as LD


# Which columns must be written as text (mirrors the generator).
TEXT_COLS = {
    "cases": {"case_id", "tier"},
    "crates": {"case_id"},
    "locations": {"case_id", "type"},
    "roads": {"case_id"},
    "waves": {"case_id"},
    "radio_log": {"case_id", "text"},
    "radio_patterns": {"case_id", "pattern"},
    "radio_reports": {"case_id", "report_a", "report_b"},
    "windows": {"case_id"},
    "incidents": {"case_id"},
    "sites": {"case_id"},
    "tour": {"case_id"},
    "pipeline_dims": {"case_id"},
    "drum_prices": {"case_id"},
    "sensor_edges": {"case_id"},
    "sensor_cover": {"case_id"},
    "safety_rules": {"case_id"},
    "safety_planted": {"case_id"},
    "rations": {"case_id"},
    "claims": {"case_id"},
}


def read_all(path):
    """Read the master workbook into {sheet: (header, [rows])}."""
    wb = load_workbook(path, read_only=True, data_only=True)
    data = {}
    order = list(wb.sheetnames)
    for title in order:
        ws = wb[title]
        it = ws.iter_rows(values_only=True)
        header = list(next(it))
        rows = [list(r) for r in it if not all(c is None for c in r)]
        data[title] = (header, rows)
    wb.close()
    return order, data


def write_all(order, data, path):
    wb = Workbook(write_only=True)
    for title in order:
        header, rows = data[title]
        ws = wb.create_sheet(title=title)
        ws.append(header)
        text_names = TEXT_COLS.get(title, set())
        text_idx = {i for i, c in enumerate(header) if c in text_names}
        for row in rows:
            out = []
            for i, v in enumerate(row):
                if i in text_idx and v is not None:
                    c = WriteOnlyCell(ws, value=str(v))
                    c.data_type = "s"
                    out.append(c)
                else:
                    out.append(v)
            ws.append(out)
    wb.save(path)


def col_index(header, name):
    return header.index(name)


def clone(data):
    return {k: (list(h), [list(r) for r in rows]) for k, (h, rows) in
            data.items()}


def rows_for_case(data, sheet, cid):
    header, rows = data[sheet]
    ci = col_index(header, "case_id")
    return [r for r in rows if str(r[ci]) == cid]


# ---------------------------------------------------------------------------
# Corruption functions: each takes a fresh copy of ``data`` and mutates ONE
# thing for the target case, returning a human-readable description of the
# break.
# ---------------------------------------------------------------------------

def break_crate_weight(data, cid):
    header, rows = data["crates"]
    ci = col_index(header, "case_id")
    wi = col_index(header, "weight")
    for r in rows:
        if str(r[ci]) == cid:
            r[wi] = 999          # out of the 1..20 range (V2)
            break
    return "crate weight set to 999 (V2 range)"


def break_duplicate_serial(data, cid):
    header, rows = data["crates"]
    ci = col_index(header, "case_id")
    si = col_index(header, "serial")
    case_rows = [r for r in rows if str(r[ci]) == cid]
    if len(case_rows) >= 2:
        case_rows[1][si] = case_rows[0][si]   # duplicate serial (V3)
    return "duplicated a crate serial (V3 uniqueness)"


def break_hq_type(data, cid):
    header, rows = data["locations"]
    ci = col_index(header, "case_id")
    li = col_index(header, "loc_id")
    ti = col_index(header, "type")
    for r in rows:
        if str(r[ci]) == cid and int(r[li]) == 0:
            r[ti] = "S"          # HQ must be type D (V3)
            break
    return "HQ location type changed from D to S (V3)"


def break_disconnect_network(data, cid):
    """Remove all but the first road of a case so the graph is disconnected
    before any closure (V4)."""
    header, rows = data["roads"]
    ci = col_index(header, "case_id")
    kept = []
    seen = 0
    for r in rows:
        if str(r[ci]) == cid:
            seen += 1
            if seen <= 1:
                kept.append(r)
        else:
            kept.append(r)
    data["roads"] = (header, kept)
    return "deleted most roads so the network is disconnected (V4)"


def break_pattern_count(data, cid):
    header, rows = data["radio_patterns"]
    ci = col_index(header, "case_id")
    cnt = col_index(header, "count")
    for r in rows:
        if str(r[ci]) == cid:
            r[cnt] = int(r[cnt]) + 7     # wrong recomputed count (V5)
            break
    return "radio pattern count falsified (V5 recompute)"


def break_edit_bound(data, cid):
    header, rows = data["cases"]
    ci = col_index(header, "case_id")
    eb = col_index(header, "edit_bound")
    for r in rows:
        if str(r[ci]) == cid:
            r[eb] = 0            # below true edit distance (V5)
            break
    return "edit_bound set to 0 below true distance (V5)"


def break_tour_length(data, cid):
    header, rows = data["cases"]
    ci = col_index(header, "case_id")
    tl = col_index(header, "tour_length")
    for r in rows:
        if str(r[ci]) == cid:
            r[tl] = int(r[tl]) + 123     # wrong planted tour length (V6)
            break
    return "tour_length falsified (V6 planted tour)"


def break_cover(data, cid):
    """Drop a planted cover node so it no longer touches every edge (V6)."""
    header, rows = data["sensor_cover"]
    ci = col_index(header, "case_id")
    case_rows = [r for r in rows if str(r[ci]) == cid]
    if case_rows:
        drop = case_rows[0]
        data["sensor_cover"] = (header, [r for r in rows if r is not drop])
    return "removed a planted cover node (V6 cover validity)"


def break_ration_target(data, cid):
    header, rows = data["cases"]
    ci = col_index(header, "case_id")
    rt = col_index(header, "rations_target")
    for r in rows:
        if str(r[ci]) == cid:
            r[rt] = int(r[rt]) + 5       # planted subset no longer sums (V6)
            break
    return "rations_target altered so planted subset mismatches (V6)"


def break_claim_cargo(data, cid):
    header, rows = data["claims"]
    ci = col_index(header, "case_id")
    cg = col_index(header, "cargo_opt")
    for r in rows:
        if str(r[ci]) == cid:
            r[cg] = int(r[cg]) + 50      # wrong knapsack optimum (V5 claims)
            break
    return "claims cargo_opt falsified (V5 tier-S claims)"


def break_header(data, cid):
    header, rows = data["windows"]
    new_header = list(header)
    new_header[1] = "win_id"            # wrong header name (V1)
    data["windows"] = (new_header, rows)
    return "renamed a 'windows' header column (V1 headers)"


# ---------------------------------------------------------------------------
# Driver
# ---------------------------------------------------------------------------

def build(master, out_dir):
    order, data = read_all(master)
    os.makedirs(out_dir, exist_ok=True)

    targets = {
        "caseA": "20-00",   # tier S
        "caseB": "20-20",   # tier M
    }

    breaks = [
        ("weight", break_crate_weight),
        ("serial", break_duplicate_serial),
        ("hqtype", break_hq_type),
        ("disconnect", break_disconnect_network),
        ("patcount", break_pattern_count),
        ("editbound", break_edit_bound),
        ("tourlen", break_tour_length),
        ("cover", break_cover),
        ("ration", break_ration_target),
        ("header", break_header),
    ]
    # claims break applies only to a tier-S case
    claims_break = ("claimcargo", break_claim_cargo)

    manifest = []
    for label, cid in targets.items():
        chosen = list(breaks)
        case_no = int(cid.split("-")[1])
        if case_no <= 19:   # tier S => has a claims row, add the claims break
            chosen = chosen[:4] + [claims_break] + chosen[4:]
        # pick five distinct breaks per valid case (the spec's minimum)
        picked = chosen[:5]
        for name, fn in picked:
            d = clone(data)
            desc = fn(d, cid)
            fname = f"broken_{label}_{name}.xlsx"
            write_all(order, d, os.path.join(out_dir, fname))
            manifest.append((fname, cid, desc))

    # also write one pristine valid copy for reference
    write_all(order, clone(data), os.path.join(out_dir, "valid_reference.xlsx"))
    return manifest


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--master", default="cases.xlsx")
    ap.add_argument("--out", default=os.path.join("validator", "tests"))
    args = ap.parse_args()
    manifest = build(args.master, args.out)
    print(f"Wrote {len(manifest)} broken copies to {args.out}:")
    for fname, cid, desc in manifest:
        print(f"  {fname:34s} [{cid}] {desc}")


if __name__ == "__main__":
    main()
