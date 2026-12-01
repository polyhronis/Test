"""Reproducible validation for the spectral strong-refutation theorem (Theorem 4).

(1) Exact enumeration: for a Pasch piece with t_i = xi_i * eta_i, xi ~ Bernoulli(rho),
    eta ~ uniform +-1, all independent:  E[X] = 0,  E[X^2] = rho^2 I_3,  ||X|| <= 2.
(2) Exact enumeration: for a line summand xi*J_l (J_l = signed triangle sigma_a sigma_b):
    E = 0,  E[(xi J_l)^2] = 2 rho I_3,  ||J_l|| = 2.
(3) Exhaustive check on small partial PG systems (n=7,15): the sparse criterion value never
    exceeds the true minimum number of violated clauses.
(4) Monte Carlo (retention model): the high-probability bounds (a)-(c) of Theorem 4 hold in
    every sample; we report the ratio observed / bound.
"""
import itertools, json, math, random, sys
from fractions import Fraction as Fr
import numpy as np
from sparse_common import spectral_bound

out = {}
# ---------- (1) Pasch piece moments, exact over all 3^4 (xi,eta) patterns ----------
def piece(t):
    t0, t1, t2, t3 = t
    ab, ac, bc = Fr(t0*t3 + t1*t2, 2), Fr(t0*t2 + t1*t3, 2), Fr(t0*t1 + t2*t3, 2)
    return [[0, ab, ac], [ab, 0, bc], [ac, bc, 0]]
ok1 = True
for rho in (Fr(1, 7), Fr(1, 3), Fr(1, 2), Fr(9, 10), Fr(1)):
    EX = [[Fr(0)]*3 for _ in range(3)]; EX2 = [[Fr(0)]*3 for _ in range(3)]
    for t in itertools.product((-1, 0, 1), repeat=4):
        w = Fr(1)
        for ti in t: w *= (1 - rho) if ti == 0 else rho / 2
        X = piece(t)
        X2 = [[sum(X[i][k]*X[k][j] for k in range(3)) for j in range(3)] for i in range(3)]
        for i in range(3):
            for j in range(3): EX[i][j] += w*X[i][j]; EX2[i][j] += w*X2[i][j]
        ok1 &= np.linalg.norm(np.array(X, dtype=float), 2) <= 2 + 1e-12
    ok1 &= all(EX[i][j] == 0 for i in range(3) for j in range(3))
    ok1 &= all(EX2[i][j] == (rho*rho if i == j else 0) for i in range(3) for j in range(3))
out["pasch_piece_moments_exact"] = bool(ok1)
# ---------- (2) line summand moments ----------
ok2 = True
for sig in itertools.product((-1, 1), repeat=3):
    J = np.array([[0, sig[0]*sig[1], sig[0]*sig[2]], [sig[0]*sig[1], 0, sig[1]*sig[2]],
                  [sig[0]*sig[2], sig[1]*sig[2], 0]], dtype=float)
    ok2 &= abs(np.linalg.norm(J, 2) - 2) < 1e-12
EJ2 = sum(np.array([[0, a*b, a*c], [a*b, 0, b*c], [a*c, b*c, 0]]) @ np.array([[0, a*b, a*c], [a*b, 0, b*c], [a*c, b*c, 0]])
          for a, b, c in itertools.product((-1, 1), repeat=3)) / 8
ok2 &= np.array_equal(EJ2, 2*np.eye(3))
out["line_summand_moments_exact"] = bool(ok2)
# ---------- (3) exhaustive soundness of the sparse criterion ----------
def lines(n): return [(a, b, a ^ b) for a in range(1, n+1) for b in range(a+1, n+1) if (a ^ b) > b]
rng = random.Random(2026); worst_gap = math.inf; cases = 0
for t, trials in ((3, 200), (4, 40)):
    n = (1 << t) - 1; Ls = lines(n)
    for _ in range(trials):
        rho = rng.choice((0.3, 0.6, 0.9, 1.0))
        cnf = [tuple(v if rng.random() < .5 else -v for v in L) for L in Ls if rng.random() < rho]
        if not cnf: continue
        b, _ = spectral_bound(n, cnf)
        X = np.array(list(itertools.product((False, True), repeat=n)))  # all assignments
        viol = np.zeros(len(X), dtype=int)
        for c in cnf:
            sat = np.zeros(len(X), dtype=bool)
            for l in c: sat |= X[:, abs(l)-1] == (l > 0)
            viol += ~sat
        worst_gap = min(worst_gap, viol.min() - b); cases += 1
out["exhaustive_cases"] = cases
out["min_(true_min_violations - criterion)"] = float(worst_gap)
out["criterion_sound_on_all_cases"] = bool(worst_gap >= -1e-9)
# ---------- (4) Monte Carlo of the probabilistic bounds (a)-(c) ----------
delta = 0.01; mc = []
for t, rho in ((8, 0.08), (8, 0.3), (9, 0.05), (9, 0.2), (10, 0.03), (10, 0.12)):
    n = (1 << t) - 1; d = (n-1)//2; L = math.log(6*n*n/delta)
    for seed in (1, 2):
        r = random.Random(seed*1000 + t)
        cnf = [tuple(v if r.random() < .5 else -v for v in Ln) for Ln in lines(n) if r.random() < rho]
        h = np.zeros(n+1)
        for c in cnf:
            for l in c: h[abs(l)] += 1 if l > 0 else -1
        b, det = spectral_bound(n, cnf)
        hb = math.sqrt(2*rho*d*L) + 2*L/3
        ub = math.sqrt(4*rho*d*L) + 4*L/3
        wb = rho*math.sqrt((d-1)*L) + 4*L/3
        mc.append({"n": n, "rho": rho, "seed": seed, "m": len(cnf),
                   "max|h_v|/bound": float(np.abs(h).max()/hb), "u/bound": float(det["u"]/ub),
                   "mean_w/bound": float(det["W_over_n"]/wb), "criterion_value": b})
out["monte_carlo"] = mc
out["monte_carlo_all_within_bounds"] = bool(all(r["max|h_v|/bound"] <= 1 and r["u/bound"] <= 1 and r["mean_w/bound"] <= 1 for r in mc))
json.dump(out, open("validate_theorem.json", "w"), indent=1)
print(json.dumps({k: v for k, v in out.items() if k != "monte_carlo"}, indent=1))
for r in mc: print({k: (round(v, 3) if isinstance(v, float) else v) for k, v in r.items()})
