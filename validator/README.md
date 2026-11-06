# LIFELINE validator

Independently recomputes everything in `cases.xlsx` and checks it against
Section 4 (checks V1–V8) plus the Section 3 variety rules. The validator never
trusts a stored field: every planted optimum, count, distance and signature is
recomputed from the raw cells and compared.

## Run

From the repository root:

```
python -m validator.validate --in cases.xlsx --seed 20 --report validation_report.txt
```

- Prints `PASS` or the list of broken rules for every one of the 50 cases.
- Prints a final `RESULT: PASS for all 50 cases.` (exit code 0) or a failure
  summary (non-zero exit code).
- `--report` additionally writes the full report to a file.

## Requirements

- Python 3.10+
- `openpyxl` (only to *read* the workbook). All checking logic is the group's
  own; no library performs a core algorithm.

## What each check covers

| Check | Covers |
|-------|--------|
| V1 | exactly the 20 sheets and headers; 50 distinct, correctly formatted `case_id`s; correct tier and scenario per `case_no` |
| V2 | every size and value is inside its tier range |
| V3 | identifiers unique/consecutive where required; every reference (road ends, targets, waves, planted items, cover nodes) exists |
| V4 | network connected before closures; waves disjoint and within the size limit |
| V5 | every pattern count and `edit_bound` correct; log parts in order and ≤10 000 symbols; tier-S claims correct |
| V6 | every planted object valid: the tour and its length, the cover, the safety assignment, the ration selection |
| V7 | the signature rules of each case (0–45) and the variety rules |
| V8 | the trap rules of cases 46–49 |

## Rejecting bad data — `tests/`

`tests/` holds broken copies of the master workbook used to prove the validator
rejects bad data. Rebuild them with:

```
python -m validator.tests.make_broken --master cases.xlsx --out validator/tests
```

Each `broken_*.xlsx` is a complete, otherwise-valid workbook with exactly one
injected fault (crate weight out of range, duplicate serial, HQ type changed,
disconnected network, falsified pattern count, bad `edit_bound`, wrong
`tour_length`, removed cover node, mismatched `rations_target`, renamed header,
or falsified claim). The two reference cases are `20-00` (tier S) and `20-20`
(tier M), each broken in at least five different ways.

`validation_report.txt` at the repository root records the full output: `PASS`
for every one of the 50 master cases, followed by the rejection (and the
specific broken rule) of every broken copy.
