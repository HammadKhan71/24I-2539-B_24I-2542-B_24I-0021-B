#!/usr/bin/env python3
"""Generate fits.csv: fit log(time) vs log(n) for each module/algorithm.
Uses simple linear regression on log10 scale.
Writes columns: module,algorithm,exponent,R2,conf_low,conf_high
"""
import csv, math, pathlib, sys
from statistics import mean

def read_results(csv_path):
    rows = []
    with open(csv_path, newline='') as f:
        reader = csv.DictReader(f)
        for r in reader:
            n = int(r.get('size2') or r['size'])
            t = float(r['time_s'])
            rows.append((r['module'], r['algorithm'], n, t))
    return rows

def fit_module(rows):
    groups = {}
    for mod, alg, n, t in rows:
        groups.setdefault((mod, alg), []).append((n, t))
    fits = []
    for (mod, alg), data in groups.items():
        if len(data) < 3:
            continue
        xs = [math.log10(n) for n, _ in data]
        ys = [math.log10(t) for _, t in data]
        x_mean = mean(xs)
        y_mean = mean(ys)
        num = sum((x - x_mean)*(y - y_mean) for x, y in zip(xs, ys))
        den = sum((x - x_mean)**2 for x in xs)
        if den == 0:
            continue
        slope = num/den
        intercept = y_mean - slope*x_mean
        ss_tot = sum((y - y_mean)**2 for y in ys)
        ss_res = sum((y - (slope*x + intercept))**2 for x, y in zip(xs, ys))
        r2 = 1 - ss_res/ss_tot if ss_tot != 0 else 1.0
        # approximate 95% CI for slope using standard error
        import numpy as np
        X = np.column_stack((np.ones(len(xs)), xs))
        y_vec = np.array(ys)
        beta = np.linalg.lstsq(X, y_vec, rcond=None)[0]
        residuals = y_vec - X.dot(beta)
        sigma2 = residuals.dot(residuals) / (len(xs)-2)
        var_beta = sigma2 * np.linalg.inv(X.T.dot(X))
        se_slope = math.sqrt(var_beta[1,1])
        ci_low = slope - 1.96*se_slope
        ci_high = slope + 1.96*se_slope
        fits.append({
            'module': mod,
            'algorithm': alg,
            'exponent': round(slope,3),
            'R2': round(r2,3),
            'conf_low': round(ci_low,3),
            'conf_high': round(ci_high,3)
        })
    return fits

def main():
    csv_path = pathlib.Path(__file__).parents[2] / 'results' / 'results.csv'
    out_path = pathlib.Path(__file__).parents[2] / 'results' / 'fits.csv'
    rows = read_results(csv_path)
    fits = fit_module(rows)
    with open(out_path, 'w', newline='') as f:
        writer = csv.DictWriter(f, fieldnames=['module','algorithm','exponent','R2','conf_low','conf_high'])
        writer.writeheader()
        for row in fits:
            writer.writerow(row)
    print(f"Wrote {len(fits)} fits to {out_path}")

if __name__ == '__main__':
    main()
