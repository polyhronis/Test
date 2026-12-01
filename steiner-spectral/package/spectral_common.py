"""Integer combinatorial construction shared by producer and verifier."""
from collections import deque
import itertools
import math
import random
from pathlib import Path

import numpy as np


def triples_for(n):
    if n < 7 or (n + 1) & n:
        raise ValueError("n must be 2^t-1 for t >= 3")
    return [(a, b, a ^ b) for a in range(1, n + 1)
            for b in range(a + 1, n + 1) if (a ^ b) > b]


def planted_owners(triples, n, capacity, rng):
    """Cover every clause by a positive literal with per-variable capacities.

    A regular triple system with degree d has 3|C| <= d|N(C)|; capacity
    floor(d/2) >= d/3, so the bipartite capacity matching exists for d>=3.
    """
    m = len(triples)
    sink = m + n + 1
    adj = [[] for _ in range(sink + 1)]

    def edge(a, b, cap):
        ai, bi = len(adj[a]), len(adj[b])
        adj[a].append([b, cap, bi])
        adj[b].append([a, 0, ai])

    for ci, triple in enumerate(triples):
        edge(0, ci + 1, 1)
        order = list(triple)
        rng.shuffle(order)
        for v in order:
            edge(ci + 1, m + v, 1)
    for v in range(1, n + 1):
        edge(m + v, sink, capacity)
    flow = 0
    while True:
        level = [-1] * len(adj)
        level[0] = 0
        queue = deque([0])
        while queue:
            u = queue.popleft()
            for v, cap, _ in adj[u]:
                if cap and level[v] < 0:
                    level[v] = level[u] + 1
                    queue.append(v)
        if level[sink] < 0:
            break
        cursor = [0] * len(adj)

        def push(u, amount):
            if u == sink:
                return amount
            while cursor[u] < len(adj[u]):
                ei = cursor[u]
                v, cap, rev = adj[u][ei]
                if cap and level[v] == level[u] + 1:
                    sent = push(v, min(amount, cap))
                    if sent:
                        adj[u][ei][1] -= sent
                        adj[v][rev][1] += sent
                        return sent
                cursor[u] += 1
            return 0

        while True:
            sent = push(0, m)
            if not sent:
                break
            flow += sent
    if flow != m:
        raise AssertionError("Balanced planted capacity matching failed")
    owners = []
    for ci in range(m):
        selected = [v - m for v, cap, _ in adj[ci + 1]
                    if m < v <= m + n and cap == 0]
        if len(selected) != 1:
            raise AssertionError("Invalid matching extraction")
        owners.append(selected[0])
    return owners


def generate(t, seed=1729, mode="random_balanced"):
    n = (1 << t) - 1
    triples = triples_for(n)
    d = (n - 1) // 2
    p = d // 2
    rng = random.Random(seed)
    incidents = [[] for _ in range(n + 1)]
    signs = [[-1] * 3 for _ in triples]
    for ci, triple in enumerate(triples):
        for pos, v in enumerate(triple):
            incidents[v].append((ci, pos))
    if mode in ("random_balanced", "lexical_balanced"):
        for v in range(1, n + 1):
            if mode == "random_balanced":
                rng.shuffle(incidents[v])
            for ci, pos in incidents[v][:p]:
                signs[ci][pos] = 1
    elif mode == "balanced_planted":
        owners = planted_owners(triples, n, p, rng)
        for ci, v in enumerate(owners):
            signs[ci][triples[ci].index(v)] = 1
        for v in range(1, n + 1):
            already = sum(signs[ci][pos] == 1 for ci, pos in incidents[v])
            options = [(ci, pos) for ci, pos in incidents[v] if signs[ci][pos] < 0]
            rng.shuffle(options)
            for ci, pos in options[:p - already]:
                signs[ci][pos] = 1
    elif mode == "all_positive":
        signs = [[1] * 3 for _ in triples]
    else:
        raise ValueError("Unknown signing mode")
    cnf = [tuple(s * v for s, v in zip(sig, triple))
           for sig, triple in zip(signs, triples)]
    if mode in ("balanced_planted", "all_positive"):
        if not all(any(lit > 0 for lit in clause) for clause in cnf):
            raise AssertionError("Planted all-true witness failed")
    return n, cnf


def matrices_from_cnf(n, cnf):
    expected = set(triples_for(n))
    seen = set()
    h = np.zeros(n + 1, dtype=np.int64)
    J = np.zeros((n, n), dtype=np.int64)
    T = np.zeros((n + 1, n + 1), dtype=np.int64)
    for clause in cnf:
        if len(clause) != 3 or any(not (1 <= abs(int(v)) <= n) for v in clause):
            raise ValueError("Expected three valid literals per clause")
        variables = tuple(abs(int(v)) for v in clause)
        canonical = tuple(sorted(variables))
        if canonical not in expected or canonical in seen:
            raise ValueError("CNF is not the required complete binary Steiner system")
        seen.add(canonical)
        signs = [1 if v > 0 else -1 for v in clause]
        tp = math.prod(signs)
        for v, s in zip(variables, signs):
            h[v] += s
        for i, j in itertools.combinations(range(3), 2):
            a, b = variables[i], variables[j]
            if J[a - 1, b - 1] != 0:
                raise ValueError("Repeated variable pair")
            J[a - 1, b - 1] = J[b - 1, a - 1] = signs[i] * signs[j]
            T[a, b] = T[b, a] = tp
    if seen != expected:
        raise ValueError("Incomplete Steiner system")
    return h, J, T


def blocks(n, T):
    for v in range(1, n + 1):
        a = np.array([x for x in range(1, n + 1) if x < (x ^ v)], dtype=int)
        b = a ^ v
        numerator = (T[a[:, None], a[None, :]] * T[b[:, None], b[None, :]]
                     + T[a[:, None], b[None, :]] * T[b[:, None], a[None, :]])
        np.fill_diagonal(numerator, 0)
        if np.any(numerator % 2):
            raise AssertionError("Nonintegral re-pairing matrix")
        yield v, a, b, numerator // 2


def dimacs(n, cnf):
    return "p cnf %d %d\n%s" % (n, len(cnf), "".join(
        " ".join(map(str, clause)) + " 0\n" for clause in cnf))


def read_dimacs(path):
    header = None
    tokens = []
    for line in Path(path).read_text().splitlines():
        if not line.strip() or line.lstrip().startswith("c"):
            continue
        if line.startswith("p "):
            parts = line.split()
            if header is not None or len(parts) != 4 or parts[:2] != ["p", "cnf"]:
                raise ValueError("Invalid DIMACS header")
            header = int(parts[2]), int(parts[3])
        else:
            tokens.extend(map(int, line.split()))
    if header is None:
        raise ValueError("Missing DIMACS header")
    cnf, clause = [], []
    for token in tokens:
        if token:
            clause.append(token)
        else:
            cnf.append(tuple(clause))
            clause = []
    if clause or len(cnf) != header[1]:
        raise ValueError("DIMACS clause count mismatch")
    return header[0], cnf


def exact_residual(M, C, r, q):
    """Return ||q²(rI-M)-CCᵀ||_infinity, with checked int64 arithmetic."""
    if C.dtype.kind not in "iu" or C.shape != M.shape:
        raise ValueError("Invalid integer Gram matrix")
    r, q = int(r), int(q)
    if r < 0 or q <= 0:
        raise ValueError("Invalid certificate scale or shift")
    max_c = max(abs(int(C.min())), abs(int(C.max())))
    max_m = max(abs(int(M.min())), abs(int(M.max())))
    size = len(M)
    max_entry = q * q * (r + max_m) + size * max_c * max_c
    if size * max_entry >= (1 << 63):
        raise ValueError("Certificate exceeds safe int64 verification arithmetic")
    C = C.astype(np.int64)
    residual = q * q * (r * np.eye(size, dtype=np.int64) - M) - C @ C.T
    return int(np.max(np.sum(np.abs(residual), axis=1)))


def final_bound(n, m, H, q, j_r, j_delta, k_rs, k_deltas):
    Q = q * q
    u_num = Q * int(j_r) + int(j_delta)
    W_num = Q * sum(map(int, k_rs)) + sum(map(int, k_deltas))
    D_num = 2 * Q * (m - H) - n * u_num
    rhs = 4 * m * Q * (n * Q + W_num)
    low, high = 0, m + 1
    while high - low > 1:
        k = (high + low) // 2
        shifted = D_num - 16 * Q * (k - 1)
        if shifted > 0 and 3 * shifted * shifted > rhs:
            low = k
        else:
            high = k
    shifted = D_num - 16 * Q * (low - 1) if low else 0
    return {"certified_unsat": low > 0, "minimum_violated_clauses": low,
            "denominator_Q": Q, "u_numerator": u_num,
            "sum_w_numerator": W_num, "D_numerator": D_num,
            "strict_rhs": rhs, "shifted_D_for_reported_bound": shifted,
            "strict_lhs_for_reported_bound": 3 * shifted * shifted}
