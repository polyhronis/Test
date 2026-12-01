"""Finite-sample illustration (not evidence for asymptotics): fixed-m PG sub-families with
m = round(alpha n^{3/2}), iid signs.  For sampled pivots s we record lambda_max(K_s), the
largest number of nonzero entries in a row of K_s (max degree D), and sqrt(D)/2.
Output: finite_sample.json"""
import json, math, random, sys
import numpy as np
sys.path.insert(0, "../sparse")
from sparse_common import partial_steiner

rows = []
for t in (8, 9, 10, 11):
    n = 2**t - 1
    for alpha in (0.25, 1.0):
        m = round(alpha * n**1.5)
        _, cnf = partial_steiner(t, m, 1)
        T = np.zeros((n+1, n+1), dtype=np.int8)
        for c in cnf:
            vs = [abs(l) for l in c]; tp = int(np.prod([1 if l > 0 else -1 for l in c]))
            for i in range(3):
                for j in range(i+1, 3): T[vs[i], vs[j]] = T[vs[j], vs[i]] = tp
        rng = random.Random(t); pivots = rng.sample(range(1, n+1), min(n, 64))
        lam, deg = [], []
        for s in pivots:
            a = np.array([x for x in range(1, n+1) if x < (x ^ s)]); b = a ^ s
            Ti = T.astype(np.int16)
            K = 0.5*(Ti[a[:, None], a[None, :]]*Ti[b[:, None], b[None, :]] + Ti[a[:, None], b[None, :]]*Ti[b[:, None], a[None, :]])
            np.fill_diagonal(K, 0)
            lam.append(float(np.linalg.eigvalsh(K)[-1])); deg.append(int((K != 0).sum(axis=1).max()))
        g = math.log(n)/math.log(math.log(n))
        r = {"n": n, "alpha": alpha, "m": m, "pivots": len(pivots), "mean_lambda_max_K": float(np.mean(lam)),
             "min_lambda_max_K": float(np.min(lam)), "mean_max_degree": float(np.mean(deg)),
             "mean_sqrtD_over_2": float(np.mean([math.sqrt(x)/2 for x in deg])),
             "asymptotic_lower_sqrt_g_over_8": math.sqrt(g)/8,
             "mean_degree_in_K": 2*(2*(m/(n*(n-1)/6))**2)*((n-1)/2 - 1)/2}
        rows.append(r); print(json.dumps(r), flush=True)
json.dump(rows, open("finite_sample.json", "w"), indent=1)
