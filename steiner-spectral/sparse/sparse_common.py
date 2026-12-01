"""Sparse sub-families of the PG(t-1,2) Steiner triple system, plus a uniform 3-SAT control.

partial_steiner(t, m, seed): m lines {a,b,a^b} chosen uniformly without replacement,
    each literal sign independent and uniform. Every pair of variables is in <= 1 clause.
uniform_3sat(n, m, seed):    m clauses on 3 distinct uniformly random variables, iid signs.
spectral_bound(n, cnf):      numerical value of the generalized criterion (floats; used only to
    locate thresholds -- an exact integer certificate can be produced as in ../package).
"""
import math, random
import numpy as np

def lines(n):
    return [(a, b, a ^ b) for a in range(1, n + 1) for b in range(a + 1, n + 1) if (a ^ b) > b]

def partial_steiner(t, m, seed):
    n = (1 << t) - 1; rng = random.Random(seed)
    chosen = rng.sample(lines(n), m)
    return n, [tuple(v if rng.random() < 0.5 else -v for v in L) for L in chosen]

def uniform_3sat(n, m, seed):
    rng = random.Random(seed)
    return n, [tuple(v if rng.random() < 0.5 else -v for v in rng.sample(range(1, n + 1), 3))
               for _ in range(m)]

def spectral_bound(n, cnf):
    """Lower bound on violated clauses for every assignment, for clause supports that are
    lines of PG(t-1,2) (n = 2^t - 1).  Generalizes eq. (5) of the paper to partial systems:
      8U >= m - H - n*lmax(-J)/2 - sqrt( n/9 * (3m + d*sum_v lmax(K_v)) ),
    with tau = 0 for absent lines.  Returns (bound, details)."""
    m = len(cnf); d = (n - 1) // 2
    h = np.zeros(n + 1); J = np.zeros((n, n)); T = np.zeros((n + 1, n + 1))
    for c in cnf:
        vs = [abs(l) for l in c]; sg = [1 if l > 0 else -1 for l in c]
        assert vs[0] ^ vs[1] ^ vs[2] == 0, "support must be a PG line"
        tp = sg[0] * sg[1] * sg[2]
        for v, s in zip(vs, sg): h[v] += s
        for i in range(3):
            for j in range(i + 1, 3):
                a, b = vs[i], vs[j]
                assert J[a-1, b-1] == 0, "pair repeated"
                J[a-1, b-1] = J[b-1, a-1] = sg[i] * sg[j]
                T[a, b] = T[b, a] = tp
    H = np.abs(h).sum()
    u = max(np.linalg.eigvalsh(-J)[-1], 0.0)
    W = 0.0
    for v in range(1, n + 1):
        a = np.array([x for x in range(1, n + 1) if x < (x ^ v)]); b = a ^ v
        K = 0.5 * (T[a[:, None], a[None, :]] * T[b[:, None], b[None, :]]
                   + T[a[:, None], b[None, :]] * T[b[:, None], a[None, :]])
        np.fill_diagonal(K, 0)
        W += max(np.linalg.eigvalsh(K)[-1], 0.0)
    cubic = math.sqrt(n / 9 * (3 * m + d * W))
    bound = (m - H - n * u / 2 - cubic) / 8
    return float(bound), {"H": float(H), "u": float(u), "W_over_n": float(W / n), "cubic": float(cubic)}
