#!/usr/bin/env python3
"""Experimental exact sufficient UNSAT certificate for signed binary STS CNFs.

Floating point proposes Gram factors. All accepted eigenvalue bounds are checked
using integer residuals. No completeness claim; no claim of established novelty.
"""
import argparse
import itertools
import json
import math
import random
import time

import numpy as np


def instance(t, seed):
    n = (1 << t) - 1
    triples = [(a, b, a ^ b) for a in range(1, n + 1)
               for b in range(a + 1, n + 1) if (a ^ b) > b]
    incidents = [[] for _ in range(n + 1)]
    signs = [[-1] * 3 for _ in triples]
    for ci, triple in enumerate(triples):
        for pos, v in enumerate(triple):
            incidents[v].append((ci, pos))
    rng = random.Random(seed)
    for v in range(1, n + 1):
        rng.shuffle(incidents[v])
        for ci, pos in incidents[v][:len(incidents[v]) // 2]:
            signs[ci][pos] = 1
    h = np.zeros(n + 1, dtype=np.int64)
    J = np.zeros((n, n), dtype=np.int64)
    T = np.zeros((n + 1, n + 1), dtype=np.int64)
    products = []
    for (a, b, c), sig in zip(triples, signs):
        tp = math.prod(sig)
        products.append(tp)
        for v, s in zip((a, b, c), sig):
            h[v] += s
        for i, j in itertools.combinations(range(3), 2):
            u, v = (a, b, c)[i], (a, b, c)[j]
            J[u - 1, v - 1] = J[v - 1, u - 1] = sig[i] * sig[j]
            T[u, v] = T[v, u] = tp
    assert np.all(h[1:] == -1)
    return n, triples, signs, h, J, T, np.array(products, dtype=np.int64)


def blocks(n, T):
    for v in range(1, n + 1):
        a = np.array([x for x in range(1, n + 1) if x < (x ^ v)], dtype=int)
        b = a ^ v
        # Re-pair each quartic term through the two pairings other than its
        # original matching. These blocks omit that matching's rank-one term.
        numerator = (T[a[:, None], a[None, :]] * T[b[:, None], b[None, :]]
                     + T[a[:, None], b[None, :]] * T[b[:, None], a[None, :]])
        np.fill_diagonal(numerator, 0)
        assert np.all(numerator % 2 == 0)
        yield v, a, b, numerator // 2


def exact_upper_bound(M, bits=18):
    """Certify lambda_max(M) <= integer b using an integer Gram witness.

    If D=q^2(rI-M)-CC^T and ||D||_infinity <= e*q^2, then
    M <= (r+e)I because CC^T is PSD and D >= -e*q^2 I.
    All products/residual checks below are exact int64 with an explicit safe
    precheck against overflow. Floating eigensolvers only choose r and C.
    """
    size = len(M)
    numerical = float(np.linalg.eigvalsh(M.astype(float))[-1])
    r = max(1, int(math.ceil(numerical + 1e-8)))
    while True:
        try:
            L = np.linalg.cholesky(r * np.eye(size) - M)
            break
        except np.linalg.LinAlgError:
            r += 1
    q = 1 << bits
    C = np.rint(q * L).astype(np.int64)
    max_c = int(np.max(np.abs(C)))
    max_m = int(np.max(np.abs(M)))
    max_entry = q * q * (r + max_m) + size * max_c * max_c
    assert size * max_entry < (1 << 63), "int64 proof arithmetic would overflow"
    D = q * q * (r * np.eye(size, dtype=np.int64) - M) - C @ C.T
    residual = int(np.max(np.sum(np.abs(D), axis=1)))
    e = (residual + q * q - 1) // (q * q)
    return r + e, {"r": r, "e": e, "q": q, "residual": residual,
                    "numerical_lambda_max": numerical}


def identity_checks(data, samples=16):
    n, triples, signs, h, J, T, products = data
    bl = list(blocks(n, T))
    rng = random.Random(811)
    checks = 0
    assignments = (itertools.product((-1, 1), repeat=n) if n <= 7 else
                   ([rng.choice((-1, 1)) for _ in range(n)] for _ in range(samples)))
    for assignment in assignments:
        x = np.array([0, *assignment], dtype=np.int64)
        cubic = sum(int(tp) * int(x[a] * x[b] * x[c])
                    for (a, b, c), tp in zip(triples, products))
        violations = sum(all(int(x[v]) * s == -1 for v, s in zip(tr, sig))
                         for tr, sig in zip(triples, signs))
        expansion = (len(triples) - int(h @ x)
                     + int(x[1:] @ J @ x[1:]) // 2 - cubic)
        assert expansion == 8 * violations
        sum_l2, quartic = 0, 0
        cubic_three = 0
        for v, a, b, K in bl:
            z = x[a] * x[b]
            lv = int(T[a, b] @ z)
            sum_l2 += lv * lv
            cubic_three += int(x[v]) * lv
            quartic += int(z @ K @ z)
        assert cubic_three == 3 * cubic
        assert sum_l2 == 3 * len(triples) + quartic
        checks += 1
    return checks


def run(t, seed):
    started = time.monotonic()
    data = instance(t, seed)
    n, triples, signs, h, J, T, products = data
    m = len(triples)
    checks = identity_checks(data, samples=4) if n <= 31 else 0
    u, j_certificate = exact_upper_bound(-J)
    w = 0
    max_residual = 0
    max_numerical = -1e30
    for v, a, b, K in blocks(n, T):
        kb, cert = exact_upper_bound(K)
        w = max(w, kb)
        max_residual = max(max_residual, cert["residual"])
        max_numerical = max(max_numerical, cert["numerical_lambda_max"])
    H = int(np.sum(np.abs(h)))
    D = 2 * (m - H) - n * u
    lhs, rhs = 3 * D * D, 4 * n * m * (1 + w)
    proved = D > 0 and lhs > rhs
    return {"t": t, "n": n, "m": m, "seed": seed,
            "identity_checks": checks, "linear_H": H,
            "certified_minus_J_bound": u, "certified_K_bound": w,
            "J_certificate": j_certificate,
            "K_max_numerical_eigenvalue": max_numerical,
            "K_max_integer_residual": max_residual,
            "D": D, "strict_test_lhs": lhs, "strict_test_rhs": rhs,
            "certified_unsat": proved,
            "violation_count_real_lower_bound": (D / 2 - math.sqrt(n * m * (1 + w) / 3)) / 8,
            "seconds": time.monotonic() - started}


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--t", type=int, nargs="+", default=[3, 4, 5, 6, 7, 8])
    ap.add_argument("--seed", type=int, default=1729)
    args = ap.parse_args()
    for t in args.t:
        print(json.dumps(run(t, args.seed)), flush=True)
