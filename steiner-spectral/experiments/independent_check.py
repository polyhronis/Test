"""Independent re-check of a Steiner spectral certificate. Uses none of the package's code.

Soundness chain re-derived here:
  8U(x) = m - h.x + x^T J x / 2 - T(x)          (exact identity)
  h.x <= H,  x^T J x >= -n * lmax(-J)
  |T| <= sqrt(m (n + sum_v lmax(K_v)) / 3)
  lmax(M) <= r + delta/q^2 whenever E = q^2 (rI - M) - C C^T has max abs row sum delta.
"""
import sys, random  # see audit note: row sums use Python integers (fixes int64 wrap)
from fractions import Fraction
import numpy as np

def read_cnf(path):
    toks, n, m = [], None, None
    for line in open(path):
        s = line.split()
        if not s or s[0] == 'c': continue
        if s[0] == 'p': n, m = int(s[2]), int(s[3]); continue
        toks += map(int, s)
    cls, cur = [], []
    for t in toks:
        if t: cur.append(t)
        else: cls.append(cur); cur = []
    assert not cur and len(cls) == m
    return n, cls

def main(cnf_path, npz_path):
    n, cls = read_cnf(cnf_path)
    m = len(cls); d = (n - 1) // 2
    # Support must be exactly the triples {a,b,a^b} of F_2^t \ 0.
    supports = {frozenset(map(abs, c)) for c in cls}
    want = {frozenset((a, b, a ^ b)) for a in range(1, n+1) for b in range(a+1, n+1) if (a ^ b) not in (0, a, b)}
    assert all(len(c) == 3 and len(set(map(abs, c))) == 3 for c in cls)
    assert len(supports) == m and supports == want, "not the complete F2 Steiner system"
    h = [0]*(n+1); J = np.zeros((n, n), dtype=np.int64); tau = {}
    for c in cls:
        sg = {abs(l): (1 if l > 0 else -1) for l in c}
        vs = sorted(sg)
        for v in vs: h[v] += sg[v]
        for i in range(3):
            for j in range(i+1, 3):
                a, b = vs[i], vs[j]
                J[a-1, b-1] = J[b-1, a-1] = sg[a]*sg[b]
        tau[frozenset(vs)] = sg[vs[0]]*sg[vs[1]]*sg[vs[2]]
    H = sum(abs(x) for x in h)
    t3 = lambda a, b: tau[frozenset((a, b, a ^ b))]
    z = np.load(npz_path, allow_pickle=False)
    q = int(z['q']); Q = q*q
    rng = random.Random(0); spot = 0

    def lam_upper(M, C, r):
        nonlocal spot
        C = np.asarray(C); s = M.shape[0]
        assert C.dtype.kind in 'iu' and C.shape == M.shape
        # Overflow guard for int64. Each entry of E has |E_ij| <= Q(|r|+mmax) + s*cmax^2, and every
        # partial sum inside C @ C.T is bounded by s*cmax^2. Row sums of |E| are computed below with
        # Python integers, but we also require the whole row sum to fit so no int64 step can wrap.
        cmax = int(np.abs(C.astype(object)).max()); mmax = int(np.abs(M).max())
        entry_bound = Q*(abs(int(r)) + mmax) + s*cmax*cmax
        assert s*entry_bound < 2**62, "certificate too large for guarded int64 arithmetic"
        E = Q*(int(r)*np.eye(s, dtype=np.int64) - M) - C.astype(np.int64) @ C.astype(np.int64).T
        for _ in range(20):   # spot-check entries with Python big integers
            i, j = rng.randrange(s), rng.randrange(s)
            exact = Q*(int(r)*(i == j) - int(M[i, j])) - sum(int(C[i, k])*int(C[j, k]) for k in range(s))
            assert exact == int(E[i, j]); spot += 1
        delta = max(sum(abs(int(v)) for v in row) for row in E.tolist())   # Python big ints
        return Fraction(int(r)) + Fraction(delta, Q)

    u = lam_upper(-J, z['j_C'], z['j_r'])
    kC, kr = z['k_C'], z['k_r']
    W = Fraction(0)
    for v in range(1, n+1):
        A = [a for a in range(1, n+1) if a < (a ^ v)]      # certificate's pair order
        P = [(a, a ^ v) for a in A]; assert len(P) == d
        K = np.zeros((d, d), dtype=np.int64)
        for i, (a, b) in enumerate(P):
            for j, (c, e) in enumerate(P):
                if i != j:
                    s2 = t3(a, c)*t3(b, e) + t3(a, e)*t3(b, c)
                    assert s2 % 2 == 0; K[i, j] = s2 // 2
        W += lam_upper(K, kC[v-1], kr[v-1])
    # Largest k with  (m - H - n u/2) - sqrt(m (n+W)/3) > 8(k-1), done exactly.
    A0 = Fraction(m - H) - n*u/2; R = Fraction(m)*(n + W)/3
    ok = lambda k: (A0 - 8*(k-1)) > 0 and (A0 - 8*(k-1))**2 > R
    k = 0
    while ok(k+1): k += 1
    print(f"n={n} m={m} H={H} u~{float(u):.4f} W~{float(W):.2f} sum_w/n~{float(W)/n:.3f}"
          f" bound~{float((A0 - R**0.5 if False else A0 - float(R)**0.5)/8):.4f}"
          f" certified_min_violations={k} bigint_spot_checks={spot}")

main(sys.argv[1], sys.argv[2])
