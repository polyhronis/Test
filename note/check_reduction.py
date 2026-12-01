"""Brute-force sanity check of the Constrained-Bit-SAT reduction.

For random small 3-CNF formulas H, build
    G = AND_i (g | a_i | z_i) & (~z_i | b_i | c_i)
and check that (1) the assignment g=1, z=0, x=0 satisfies G, and
(2) G with g=0 is satisfiable exactly when H is.
Literals are nonzero ints: +k means variable k, -k its negation (1-indexed).
"""
import itertools
import random


def satisfies(assignment, clauses):
    return all(any(assignment[abs(l) - 1] == (l > 0) for l in c) for c in clauses)


def find_solution(clauses, n_vars, fixed=None):
    fixed = fixed or {}
    for a in itertools.product([False, True], repeat=n_vars):
        if any(a[v] != val for v, val in fixed.items()):
            continue
        if satisfies(a, clauses):
            return a
    return None


def reduce(H, n):
    g = n + 1
    G = []
    for i, (a, b, c) in enumerate(H):
        z = n + 2 + i
        G += [[g, a, z], [-z, b, c]]
    return G, g, n + 1 + len(H)


def main(trials=3000, seed=1):
    rng = random.Random(seed)
    mismatches = 0
    for _ in range(trials):
        n, m = rng.randint(1, 4), rng.randint(1, 5)
        H = [[rng.choice([1, -1]) * rng.randint(1, n) for _ in range(3)]
             for _ in range(m)]
        G, g, N = reduce(H, n)
        w = [False] * n + [True] + [False] * m
        assert satisfies(w, G), "supplied assignment must satisfy G"
        h_sat = find_solution(H, n) is not None
        g0_sat = find_solution(G, N, {g - 1: False}) is not None
        mismatches += h_sat != g0_sat
    print(f"trials: {trials}, mismatches: {mismatches}")
    return mismatches


if __name__ == "__main__":
    raise SystemExit(1 if main() else 0)
