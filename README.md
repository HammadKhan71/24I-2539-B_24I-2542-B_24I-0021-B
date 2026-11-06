# LIFELINE — Algorithmic Relief-Command Engine (Iteration 1)

Group **24I-2539-B_24I-2542-B_24I-0021-B** · Section B · group seed **s = 20**.

**Members:** Hammad Ullah Khan (24I-2539-B) · Ali Bin Tariq (24I-0021-B) · Afaq Amin (24I-2542-B).

This repository holds Iteration 1 of the LIFELINE case study: a seeded data
**generator**, an independent **validator**, the generated master dataset
`cases.xlsx` (50 cases, 20 sheets), the approach note and the algorithm-
selection proposal.

## Quick start

```bash
pip install openpyxl

# 1) reproduce the dataset from the group seed
python -m generator.generate --seed 20 --out cases.xlsx

# 2) validate it (recomputes everything; expects PASS for all 50 cases)
python -m validator.validate --in cases.xlsx --seed 20 --report validation_report.txt

# 3) (optional) rebuild the broken rejection tests and the full report
python -m validator.tests.make_broken --master cases.xlsx --out validator/tests
python build_report.py
```

## Contents

| Path | What it is |
|------|------------|
| `cases.xlsx` | master dataset — 50 cases across 20 sheets, written only by the generator |
| `generator/` | the seeded generator (`README.md` has the one reproduce command) |
| `validator/` | the independent validator and its `tests/` broken copies |
| `validation_report.txt` | validator output: PASS for all 50 cases + rejection of every broken copy |
| `approach.md` | the approach note (Section 5, four parts) |
| `proposal.md` | the two-page algorithm-selection report (Section 6) |
| `members.txt` | three roll numbers/sections and the group number |
| `repository.txt` | link to the private GitHub repository |

## Design notes

- **Reproducible.** All randomness derives from `s` and the case number `k`
  (Section 1); regeneration is byte-identical on any machine.
- **Correct by construction.** Every planted object (tour length, vertex cover,
  SAT assignment, ration subset, pattern counts, edit bound, tier-S claims) is
  built to be correct and is re-checked independently by the validator, which
  never trusts a stored field.
- **Own algorithms.** `openpyxl` is used only to read/write Excel. All core
  algorithms (knapsack, scheduling, rod cutting, Held–Karp TSP, vertex cover,
  edit distance, KMP-style counting, connectivity, Dijkstra) are the group's.

See `generator/README.md` and `validator/README.md` for module-level detail.
