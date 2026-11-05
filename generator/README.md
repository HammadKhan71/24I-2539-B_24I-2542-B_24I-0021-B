# LIFELINE generator

Writes `cases.xlsx` (50 cases, 20 sheets) for the LIFELINE case study from the
group seed. All randomness derives from the seed `s` and the case number `k`
(Section 1), so the file is byte-reproducible on any machine.

## One command to reproduce the dataset

From the repository root:

```
python -m generator.generate --seed 20 --out cases.xlsx
```

- `--seed` is the group seed `s` (our group number). **Our seed is `20`.**
- `--out` is the output workbook path (default `cases.xlsx`).

## Requirements

- Python 3.10+
- `openpyxl` (Excel writer) — the only non-standard dependency:

```
pip install openpyxl
```

`openpyxl` is used only to *write* the workbook (data handling). Every core
algorithm — knapsack, interval scheduling, rod cutting, Held–Karp TSP, vertex
cover, edit distance, pattern counting, graph connectivity and shortest paths —
is implemented by the group in `generator/claims.py`, `generator/graphs.py` and
`generator/builders.py`. No library performs the algorithm being planted.

## Layout

| File | Role |
|------|------|
| `generate.py`  | entry point, driver, variety-rule enforcement, Excel writer |
| `config.py`    | tiers, per-tier ranges, sheet/column definitions, alphabet |
| `rng.py`       | deterministic per-case seeded RNG streams |
| `graphs.py`    | connectivity, BFS hops, Dijkstra cost, spanning tree |
| `builders.py`  | per-module builders for one case (all 20 sheets) |
| `claims.py`    | exact tier-S optima that are planted and later re-checked |
| `traps.py`     | the four hostile trap cases (46–49) |

## How correctness is guaranteed

Planted objects are correct *by construction*: the tour is measured, not
guessed; the vertex cover is built to touch every edge; the safety assignment
satisfies every clause it generates; the ration subset is summed to set the
target; pattern counts and the edit bound are computed exactly. Cross-case
variety rules (Section 3) are enforced by re-rolling a case's independent RNG
salt until the required quota/band is met, which never disturbs other cases.

Run the validator afterwards to confirm:

```
python -m validator.validate --in cases.xlsx --seed 20 --report validation_report.txt
```
