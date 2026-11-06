"""
Build validation_report.txt: run the validator on the master workbook (expect
PASS for all 50 cases) and on every broken copy in validator/tests/ (expect a
rejection with the specific broken rule).
"""

from __future__ import annotations

import glob
import os

from validator.validate import validate_workbook

SEED = 20
MASTER = "cases.xlsx"
TESTS_DIR = os.path.join("validator", "tests")
OUT = "validation_report.txt"


def main():
    lines = []
    lines.append("LIFELINE validation report")
    lines.append(f"group seed s = {SEED}")
    lines.append("=" * 70)
    lines.append("")

    # --- master dataset --------------------------------------------------
    lines.append("PART 1 — master dataset (cases.xlsx)")
    lines.append("-" * 70)
    ok, errors, case_results = validate_workbook(MASTER, SEED)
    for cid in sorted(case_results,
                      key=lambda c: (int(c.split('-')[0]), int(c.split('-')[1]))):
        errs = case_results[cid]
        if errs:
            lines.append(f"{cid}: FAIL")
            for e in errs:
                lines.append(f"    - {e.split(': ', 1)[-1]}")
        else:
            lines.append(f"{cid}: PASS")
    non_case = [e for e in errors
                if not any(e.startswith(cid + ":") for cid in case_results)]
    if non_case:
        lines.append("Dataset-level checks:")
        for e in non_case:
            lines.append(f"    - {e}")
    lines.append("")
    if ok:
        lines.append("MASTER RESULT: PASS for all 50 cases.")
    else:
        lines.append(f"MASTER RESULT: FAIL ({len(errors)} broken rule(s)).")
    lines.append("")

    # --- broken copies ---------------------------------------------------
    lines.append("PART 2 — broken copies (validator/tests/) must be rejected")
    lines.append("-" * 70)
    broken = sorted(glob.glob(os.path.join(TESTS_DIR, "broken_*.xlsx")))
    all_rejected = True
    for path in broken:
        name = os.path.basename(path)
        bok, berrors, bcase = validate_workbook(path, SEED)
        if bok:
            all_rejected = False
            lines.append(f"{name}: NOT REJECTED (validator missed the fault!)")
        else:
            lines.append(f"{name}: REJECTED ({len(berrors)} broken rule(s))")
            # show the first few distinct broken rules
            shown = 0
            seen = set()
            for e in berrors:
                msg = e.split(': ', 1)[-1]
                if msg in seen:
                    continue
                seen.add(msg)
                lines.append(f"    - {e}")
                shown += 1
                if shown >= 4:
                    break
        lines.append("")

    lines.append("=" * 70)
    if ok and all_rejected:
        lines.append("OVERALL: PASS — all 50 master cases valid; every broken "
                     "copy rejected.")
    else:
        lines.append("OVERALL: ATTENTION — see failures above.")

    report = "\n".join(lines) + "\n"
    with open(OUT, "w", encoding="utf-8") as f:
        f.write(report)
    print(report)


if __name__ == "__main__":
    main()
