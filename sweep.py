"""Compare retry policies over seeds and API capacities."""
import csv, statistics
from model import run

rows = []
for capacity in (15, 20, 25):
    for policy in ("immediate", "fixed", "exponential"):
        runs = [run(policy, steps=200, seed=s, capacity=capacity) for s in range(10)]
        row = {"capacity": capacity, "policy": policy}
        for k in ("completed", "dropped", "wasted_share", "mean_wait", "p95_wait"):
            row[k] = round(statistics.mean(r[k] for r in runs), 3)
        rows.append(row)
        print(row)

with open("results/sweep.csv", "w", newline="") as f:
    w = csv.DictWriter(f, fieldnames=list(rows[0]))
    w.writeheader(); w.writerows(rows)
