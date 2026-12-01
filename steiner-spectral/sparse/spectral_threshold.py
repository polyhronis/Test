"""Smallest m (as a multiple of n^1.5) at which the spectral criterion certifies UNSAT,
on random partial PG Steiner systems with iid signs.  Output: spectral_threshold.json"""
import json, sys, time
from sparse_common import partial_steiner, spectral_bound
rows = []
for t in (7, 8, 9, 10):
    n = (1 << t) - 1; total = n * (n - 1) // 6
    for c in (0.25, 0.5, 0.75, 1.0, 1.25, 1.5, 2.0, 2.5, 3.0):
        m = int(round(c * n ** 1.5))
        if m > total: continue
        for seed in (1, 2, 3):
            t0 = time.perf_counter()
            b, det = spectral_bound(n, partial_steiner(t, m, seed)[1])
            r = {"n": n, "m": m, "c": c, "density": m / n, "seed": seed, "bound": float(b),
                 "certified": bool(b > 0), **det, "seconds": time.perf_counter() - t0}
            rows.append(r); print(json.dumps(r), flush=True)
            json.dump(rows, open("spectral_threshold.json", "w"), indent=1)
