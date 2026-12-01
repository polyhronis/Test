r"""Exact, reproducible checks of the combinatorial and probabilistic facts used in
'A Spectral Obstruction in Random Projective-Steiner 3-SAT'.  Writes check_obstruction.json.

 1. Quotient partition: for every pivot s of PG(t-1,2), t=3..7, the pairs {a,a^s} partition
    V\{s}; quotient lines lift to 4 original lines; lifts of distinct quotient lines are
    disjoint and together are exactly the lines not containing s; every off-diagonal entry of
    K_s lies in exactly one quotient line.
 2. Triangle decomposition: on random sparse signed sub-families, K_s computed from its
    definition equals the sum of the 3x3 pieces (exact rational arithmetic).
 3. Local event probabilities (exact, Fractions, several rho): Pr[piece has exactly one
    nonzero edge and it is incident to a designated center] = 4 rho^2 (1-rho)^2;
    Pr[a specified edge is nonzero] = 2 rho^2 - 3/2 rho^4; E X = 0, E X^2 = rho^2 I.
 3b. Support-only versions (all 16 sign patterns): a support success gives, for every signing,
    a unique entry +-1/2 incident to the center at a support-determined position; an entry
    whose two lift pairs are not fully retained is 0 for every signing; probabilities
    4 rho^2 (1-rho)^2 and 2 rho^2 - rho^4.
 4. Subspace structure: for a subspace W0 of the quotient (|W0| = h), each center i in W0\0
    has (d+1-h)/2 quotient lines {i,a,a+i} with a outside W0; families of distinct centers
    are disjoint; every coset outside W0 holds h/2 trials of center i; for a, b in distinct
    cosets outside W0 the quotient line {a,b,a+b} misses W0.
 5. Signed star K_{1,k} with edge weights +-1/2 has top eigenvalue sqrt(k)/2.
 6. Binomial mode bound used in the paper (Lemma 4.3, via Robbins' Stirling bounds):
    Pr[Bin(M, m/M) = m] >= 1/(3 sqrt m)  (exact Fractions for small M, log-gamma for large M).
"""
import itertools, json, math, random
from fractions import Fraction as Fr
import numpy as np

R = {}
def pg_lines(n): return [frozenset((a, b, a ^ b)) for a in range(1, n+1) for b in range(a+1, n+1) if (a ^ b) > b]

# ---- 1. quotient partition --------------------------------------------------------------
ok = True
for t in range(3, 8):
    n = 2**t - 1; L = set(pg_lines(n))
    for s in range(1, n+1):
        pairs = [frozenset((a, a ^ s)) for a in range(1, n+1) if a < (a ^ s) and a != s]
        ok &= sorted(x for p in pairs for x in p) == [x for x in range(1, n+1) if x != s]
        cls = {p: min(p) for p in pairs}             # quotient point = pair
        qlines = {frozenset((pa, pb, frozenset((min(pa) ^ min(pb), min(pa) ^ min(pb) ^ s))))
                  for pa in pairs for pb in pairs if pa != pb}
        ok &= len(qlines) == len(pairs) * (len(pairs) - 1) // 6
        covered = []
        for Q in qlines:
            pa, pb, pc = list(Q)
            lifts = {frozenset((x, y, x ^ y)) for x in pa for y in pb}
            ok &= len(lifts) == 4 and all(l in L and (x ^ y) in pc for l in lifts for x in pa for y in pb if frozenset((x, y, x ^ y)) == l)
            covered += list(lifts)
        ok &= len(covered) == len(set(covered)) and set(covered) == {l for l in L if s not in l}
        edges = [frozenset((pa, pb)) for Q in qlines for pa, pb in itertools.combinations(Q, 2)]
        ok &= len(edges) == len(set(edges)) == len(pairs) * (len(pairs) - 1) // 2
R["1_quotient_partition_t3_to_7"] = bool(ok)

# ---- 2. triangle decomposition on sparse random instances -------------------------------
rng = random.Random(7); ok = True; cnt = 0
for t in (3, 4, 5, 6):
    n = 2**t - 1; L = pg_lines(n)
    for rep in range(6):
        rho = rng.choice((0.2, 0.5, 1.0))
        tau = {l: rng.choice((-1, 1)) for l in L if rng.random() < rho}
        T = lambda a, b: tau.get(frozenset((a, b, a ^ b)), 0)
        for s in range(1, n+1):
            A = [a for a in range(1, n+1) if a < (a ^ s) and a != s]; idx = {a: i for i, a in enumerate(A)}
            rep_ = lambda x: min(x, x ^ s)
            d = len(A)
            K = [[Fr(0)]*d for _ in range(d)]
            for i, a in enumerate(A):
                for j, c in enumerate(A):
                    if i != j:
                        b, e = a ^ s, c ^ s
                        K[i][j] = Fr(T(a, c)*T(b, e) + T(a, e)*T(b, c), 2)
            S = [[Fr(0)]*d for _ in range(d)]
            seen = set()
            for a in A:
                for b in A:
                    if a == b: continue
                    c = rep_(a ^ b)
                    Q = frozenset((a, b, c))
                    if Q in seen: continue
                    seen.add(Q)
                    t0, t1, t2, t3 = T(a, b), T(a, b ^ s), T(a ^ s, b), T(a ^ s, b ^ s)
                    # lines: {a,b,a^b}, {a,b^s,a^b^s}, {a^s,b,a^b^s}, {a^s,b^s,a^b}
                    w = {(a, b): Fr(t0*t3 + t1*t2, 2), (a, c): Fr(t0*t2 + t1*t3, 2), (b, c): Fr(t0*t1 + t2*t3, 2)}
                    for (x, y), v in w.items():
                        S[idx[x]][idx[y]] += v; S[idx[y]][idx[x]] += v
            ok &= K == S; cnt += 1
R["2_triangle_decomposition_exact"] = bool(ok); R["2_blocks_checked"] = cnt

# ---- 3. local probabilities -------------------------------------------------------------
ok = True
for rho in (Fr(1, 10), Fr(1, 4), Fr(1, 2), Fr(3, 4)):
    p_star = Fr(0); p_edge = Fr(0); EX = [Fr(0)]*3; EX2d = Fr(0); EX2o = Fr(0)
    for tt in itertools.product((-1, 0, 1), repeat=4):
        w = Fr(1)
        for x in tt: w *= (1 - rho) if x == 0 else rho / 2
        t0, t1, t2, t3 = tt
        ab, ac, bc = Fr(t0*t3 + t1*t2, 2), Fr(t0*t2 + t1*t3, 2), Fr(t0*t1 + t2*t3, 2)
        # center = a: exactly one nonzero edge overall, incident to a, value +-1/2
        nz = [e for e in (ab, ac, bc) if e != 0]
        if len(nz) == 1 and bc == 0 and abs(nz[0]) == Fr(1, 2): p_star += w
        if ab != 0: p_edge += w
        EX[0] += w*ab; EX[1] += w*ac; EX[2] += w*bc
        EX2d += w*(ab*ab + ac*ac); EX2o += w*(ac*bc)
    ok &= p_star == 4*rho**2*(1 - rho)**2 and p_edge == 2*rho**2 - Fr(3, 2)*rho**4
    ok &= EX == [0, 0, 0] and EX2d == rho**2 and EX2o == 0
R["3_local_probabilities_exact"] = bool(ok)

# ---- 3b. support-only (sign-uniform) facts used by the strengthened theorem ---------------
# Retention pattern r in {0,1}^4; signs arbitrary.  Entries: ab<->pairs {0,3},{1,2};
# ac<->{0,2},{1,3}; bc<->{0,1},{2,3}.  Center = a.
ok = True
center_pairs = [(0, 3), (1, 2), (0, 2), (1, 3)]          # pairs giving an entry incident to a
for rho in (Fr(1, 10), Fr(1, 3), Fr(3, 4)):
    p_succ = Fr(0); p_bad = Fr(0)
    for r in itertools.product((0, 1), repeat=4):
        w = Fr(1)
        for x in r: w *= rho if x else 1 - rho
        kept = tuple(i for i in range(4) if r[i])
        succ = len(kept) == 2 and kept in center_pairs
        bad_ab = (r[0] and r[3]) or (r[1] and r[2])          # a lift pair of entry ab fully kept
        if succ: p_succ += w
        if bad_ab: p_bad += w
        for sg in itertools.product((-1, 1), repeat=4):
            t = [sg[i]*r[i] for i in range(4)]
            ab, ac, bc = Fr(t[0]*t[3] + t[1]*t[2], 2), Fr(t[0]*t[2] + t[1]*t[3], 2), Fr(t[0]*t[1] + t[2]*t[3], 2)
            if succ:   # for every signing: unique nonzero entry, +-1/2, incident to a, position fixed by support
                nz = [(name, v) for name, v in (("ab", ab), ("ac", ac), ("bc", bc)) if v != 0]
                ok &= len(nz) == 1 and nz[0][0] == ("ab" if kept in [(0, 3), (1, 2)] else "ac") and abs(nz[0][1]) == Fr(1, 2)
            if not bad_ab: ok &= ab == 0                    # for every signing
    ok &= p_succ == 4*rho**2*(1 - rho)**2 and p_bad == 2*rho**2 - rho**4
R["3b_support_only_success_and_zero_entry_all_signings"] = bool(ok)

# ---- 4. subspace / coset structure in the quotient F_2^{k} --------------------------------
ok = True
for kq in range(3, 9):                      # quotient F_2^kq, d+1 = 2^kq
    N = 2**kq
    for w0 in range(1, kq):                 # W0 = span of first w0 basis vectors
        h = 2**w0; W0 = set(range(h))
        fam = {}
        for i in range(1, h):
            fam[i] = {frozenset((i, a, a ^ i)) for a in range(1, N) if a not in W0}
            ok &= len(fam[i]) == (N - h) // 2
            for C in range(h, N, h):        # cosets C + W0 outside W0
                coset = set(range(C, C + h))
                ok &= sum(1 for Q in fam[i] if (Q - {i}) <= coset) == h // 2
        allf = [Q for i in fam for Q in fam[i]]
        ok &= len(allf) == len(set(allf))
        for a in range(h, N):
            for b in range(h, N):
                if a // h != b // h: ok &= (a ^ b) not in W0
R["4_subspace_coset_structure"] = bool(ok)

# ---- 5. signed star eigenvalue ----------------------------------------------------------
ok = True
for k in range(1, 40):
    S = np.zeros((k+1, k+1)); sg = np.random.default_rng(k).choice([-.5, .5], size=k)
    S[0, 1:] = sg; S[1:, 0] = sg
    ok &= abs(np.linalg.eigvalsh(S)[-1] - math.sqrt(k)/2) < 1e-12
R["5_signed_star_top_eigenvalue"] = bool(ok)

# ---- 6. binomial mode lower bound -------------------------------------------------------
ok = True; worst = math.inf
for M in range(1, 120):
    for m in range(1, M):
        p = Fr(m, M); pr = math.comb(M, m) * p**m * (1 - p)**(M - m)
        ok &= pr * pr * 9 * m >= 1                       # exact: Pr^2 >= 1/(9m)
for M in (10**4, 10**6, 10**8):
    for m in (1, 7, 1000, M // 3, M // 2, M - 1):
        lp = (math.lgamma(M+1) - math.lgamma(m+1) - math.lgamma(M-m+1)
              + m*math.log(m/M) + (M-m)*math.log1p(-m/M))
        worst = min(worst, lp + 0.5*math.log(9*m)); ok &= lp + 0.5*math.log(9*m) > 1e-9
R["6_binomial_mode_bound"] = bool(ok); R["6_min_log_margin_large_M"] = worst
with open("check_obstruction.json", "w") as f: json.dump(R, f, indent=1); print(json.dumps(R, indent=1))
