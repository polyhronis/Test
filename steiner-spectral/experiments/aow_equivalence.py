"""Check: K_s equals the crossed (Allen-O'Donnell-Witmer-style) flattening block, symmetrized.

Crossed flattening of sum_v L_v(x)^2: index rows/cols by ordered pairs (a,c),
M[(a,c),(b,d)] = tau(a,b,a^b) * tau(c,d,c^d)   when a^b == c^d and a,b,c,d distinct.
Nonzero entries need a^c == b^d, so M is block diagonal by s = a^c.  We check that on the
symmetric subspace (y_(a,c) = y_(c,a)) block s equals 2*K_s, and that the uncrossed
flattening blocks are rank one (eigenvalue d-1), which is why crossing is needed.
"""
import random, sys
import numpy as np
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "package"))
from spectral_common import generate, matrices_from_cnf, blocks

for t, seed in ((4, 1), (5, 7), (6, 3)):
    n, cnf = generate(t, seed, "random_balanced")
    h, J, T = matrices_from_cnf(n, cnf)
    worst = 0.0; worst_uncrossed = 0.0
    for s, a, b, K in blocks(n, T):
        pairs = list(zip(a.tolist(), b.tolist()))          # unordered pairs {p, p^s}, package order
        d = len(pairs)
        ordered = [(p, q) for p, q in pairs] + [(q, p) for p, q in pairs]
        idx = {op: i for i, op in enumerate(ordered)}
        M = np.zeros((2*d, 2*d))
        for (p, r) in ordered:
            for (q, u) in ordered:
                if len({p, q, r, u}) == 4 and (p ^ q) == (r ^ u):
                    M[idx[(p, r)], idx[(q, u)]] = T[p, q] * T[r, u]
        P = np.zeros((2*d, d))                              # orthonormal basis of symmetric subspace
        for i in range(d):
            P[i, i] = P[d + i, i] = 2 ** -0.5
        worst = max(worst, np.abs(P.T @ M @ P - 2 * K).max())
        # uncrossed flattening for pivot s: tau_ab tau_cd outer product (off-diagonal)
        tv = np.array([T[p, q] for p, q in pairs], dtype=float)
        U = np.outer(tv, tv); np.fill_diagonal(U, 0)
        worst_uncrossed = max(worst_uncrossed, abs(np.linalg.eigvalsh(U).max() - (d - 1)))
    print(f"n={n}: max |P^T M_s P - 2 K_s| = {worst:.2e};  uncrossed lambda_max == d-1 (err {worst_uncrossed:.1e})")
