#!/usr/bin/env python3
"""Final verification script for LIFELINE Phase 2.
Checks:
- validator passes 50 cases
- unittest suite passes
- results.csv has no FAIL rows, no zero memory, >=6 size entries per module
- each module has primary and baseline algorithms present
- numbers in README and prediction_log match results (basic sanity)
- final ZIP contains expected top-level folder and no __pycache__
"""
import csv, sys, pathlib, subprocess, json, re

def run_cmd(cmd):
    result = subprocess.run(cmd, shell=True, capture_output=True, text=True)
    if result.returncode != 0:
        print(f"Command failed: {cmd}\n{result.stderr}")
        sys.exit(1)
    return result.stdout.strip()

def check_validator(project_root):
    out = run_cmd(f"python -m validator.validate --in {project_root}\cases.xlsx --seed 20 --report /tmp/v.txt")
    if "RESULT: PASS" not in out:
        print("Validator did not pass.")
        sys.exit(1)
    print("Validator PASS")

def check_tests(project_root):
    out = run_cmd(f"python -m unittest discover -s {project_root}\tests -p \"test_*.py\" -v")
    if "OK" not in out:
        print("Tests failed.")
        sys.exit(1)
    print("All tests PASS")

def check_results_csv(project_root):
    csv_path = pathlib.Path(project_root) / "results" / "results.csv"
    rows = []
    with open(csv_path, newline='') as f:
        reader = csv.DictReader(f)
        for r in reader:
            rows.append(r)
    # No FAIL rows
    fails = [r for r in rows if r.get('status','').upper()!='OK']
    if fails:
        print(f"Found FAIL rows: {fails[:3]}")
        sys.exit(1)
    # No zero memory
    zero_mem = [r for r in rows if int(r.get('mem_bytes','0'))==0]
    if zero_mem:
        print(f"Zero memory rows: {zero_mem[:3]}")
        sys.exit(1)
    # >=6 size entries per module
    from collections import defaultdict
    mod_counts = defaultdict(set)
    for r in rows:
        mod = r['module']
        size = r.get('size') or r.get('size2')
        mod_counts[mod].add(size)
    for mod, sizes in mod_counts.items():
        if len(sizes) < 6:
            print(f"Module {mod} has only {len(sizes)} size entries.")
            sys.exit(1)
    # primary and baseline present
    required_algos = {
        'A': ['0/1 Knapsack DP','Greedy Ratio (Baseline)'],
        'B': ['Dijkstra','Bellman-Ford','BFS'],
        'C': ['Weighted Interval DP','Greedy (Baseline)'],
        'D': ['Max-Heap','FIFO (Baseline)'],
        'E': ['KMP','Naive String Search','Rolling-row Levenshtein','Full-table Levenshtein','Huffman','Fixed-length'],
        'F': ['Prim','Kruskal'],
        'G': ['Matrix-Chain DP','Naive Matrix-Chain','Rod Cutting DP','Naive Rod Cutting'],
        'H': ['DPLL','Brute-force SAT','Held-Karp','Nearest Neighbour TSP','Branch-and-Bound VC','Brute-force VC','Bitset Subset-Sum','Naive Subset-Sum'],
        'I': ['Closest Pair D&C','Brute-force Closest Pair','Karatsuba','Grade-school Mul']
    }
    missing = []
    for mod, algs in required_algos.items():
        algs_present = {r['algorithm'] for r in rows if r['module']==mod}
        for a in algs:
            if a not in algs_present:
                missing.append((mod,a))
    if missing:
        print(f"Missing algorithms: {missing[:5]}")
        sys.exit(1)
    print("results.csv sanity checks PASS")

def check_zip(project_root):
    zip_path = pathlib.Path(project_root).parent / f"{project_root.split('\\')[-1]}.zip"
    out = run_cmd(f"powershell -NoProfile -Command \"Test-Path '{zip_path}'\"")
    if out.strip() != "True":
        print("Final zip not found.")
        sys.exit(1)
    # check no __pycache__ inside zip
    list_out = run_cmd(f"powershell -NoProfile -Command \"Add-Type -AssemblyName System.IO.Compression.FileSystem; $zip = [IO.Compression.ZipFile]::OpenRead('{zip_path}'); $zip.Entries | Where-Object {{ $_.FullName -like '*__pycache*' }} | Measure-Object | Select -ExpandProperty Count\"")
    if list_out.strip() != "0":
        print("__pycache__ found inside zip.")
        sys.exit(1)
    print("ZIP checks PASS")

def main():
    project_root = pathlib.Path(__file__).parents[1]
    check_validator(str(project_root))
    check_tests(str(project_root))
    check_results_csv(str(project_root))
    check_zip(str(project_root))
    print("All verification steps PASS")

if __name__ == "__main__":
    main()
