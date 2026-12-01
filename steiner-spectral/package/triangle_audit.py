#!/usr/bin/env python3
"""Exact audit of quotient-triangle decomposition for spectral_probe K_v.

The deterministic identity holds for every sign pattern. Independence and
matrix-Bernstein statements require iid original clause-product signs, not the
balanced-literal generator used by spectral_probe.instance.
"""

import argparse
import hashlib
import importlib.util
import itertools
import json
import math
import random
import time
from collections import Counter
from fractions import Fraction
from pathlib import Path

import numpy as np


def triangle(weights):
    a, b, c, d = weights
    x, y, z = (a * d + b * c) // 2, (a * c + b * d) // 2, (a * b + c * d) // 2
    return np.array([[0, x, y], [x, 0, z], [y, z, 0]], dtype=np.int64)


def local_enumeration():
    total = np.zeros((3, 3), dtype=np.int64)
    total_square = np.zeros((3, 3), dtype=np.int64)
    rows = []
    for weights in itertools.product((-1, 1), repeat=4):
        X = triangle(weights)
        active = math.prod(weights) == 1
        if active:
            assert all(abs(X[i, j]) == 1 for i, j in ((0, 1), (0, 2), (1, 2)))
            assert int(X[0, 1] * X[0, 2] * X[1, 2]) == 1
            assert np.array_equal(X @ X, X + 2 * np.eye(3, dtype=np.int64))
        else:
            assert not np.any(X)
        total += X
        total_square += X @ X
        rows.append({"lift_products": weights, "active": active, "matrix": X.tolist()})
    assert not np.any(total)
    assert np.array_equal(total_square, 16 * np.eye(3, dtype=np.int64))
    return {"cases": rows, "active_cases": sum(row["active"] for row in rows),
            "sum_X": total.tolist(), "sum_X_squared": total_square.tolist(),
            "mean_denominator": 16, "operator_norm_bound": 2}


def triple_list(n):
    return [(a, b, a ^ b) for a in range(1, n + 1)
            for b in range(a + 1, n + 1) if (a ^ b) > b]


def T_from_products(n, triples, products):
    T = np.zeros((n + 1, n + 1), dtype=np.int64)
    for triple, product in zip(triples, products):
        for a, b in itertools.combinations(triple, 2):
            T[a, b] = T[b, a] = product
    return T


def reconstruct(probe, n, triples, products, T):
    original = {tuple(triple): int(product) for triple, product in zip(triples, products)}
    summaries = []
    for v, representatives, mates, expected_K in probe.blocks(n, T):
        d = len(representatives)
        index = {int(point): i for i, pair in enumerate(zip(representatives, mates)) for point in pair}
        reconstructed = np.zeros((d, d), dtype=np.int64)
        lifted_clauses = set()
        edge_count = Counter()
        vertex_degree = Counter()
        active_count = 0
        quotient_count = 0
        for i in range(d):
            for j in range(i + 1, d):
                a, b = int(representatives[i]), int(representatives[j])
                c = a ^ b
                k = index[c]
                if k <= j:
                    continue
                lifts = [tuple(sorted(triple)) for triple in (
                    (a, b, c), (a, b ^ v, c ^ v),
                    (a ^ v, b, c ^ v), (a ^ v, b ^ v, c))]
                assert len(set(lifts)) == 4
                assert not lifted_clauses.intersection(lifts)
                lifted_clauses.update(lifts)
                weights = [original[triple] for triple in lifts]
                X = triangle(weights)
                coordinates = (i, j, k)
                for u in range(3):
                    vertex_degree[coordinates[u]] += 1
                    for w in range(u + 1, 3):
                        edge = tuple(sorted((coordinates[u], coordinates[w])))
                        edge_count[edge] += 1
                        reconstructed[coordinates[u], coordinates[w]] += X[u, w]
                        reconstructed[coordinates[w], coordinates[u]] += X[w, u]
                quotient_count += 1
                active_count += int(math.prod(weights) == 1)
        assert quotient_count == d * (d - 1) // 6
        assert len(edge_count) == d * (d - 1) // 2 and set(edge_count.values()) == {1}
        assert set(vertex_degree.values()) == {(d - 1) // 2}
        assert lifted_clauses == {triple for triple in triples if v not in triple}
        assert np.array_equal(reconstructed, expected_K)
        summaries.append({"v": int(v), "d": d, "quotient_triangles": quotient_count,
                          "active_triangles": active_count, "edges_partitioned": len(edge_count),
                          "original_clauses_partitioned": len(lifted_clauses),
                          "iid_variance_parameter": (d - 1) // 2,
                          "exact_matrix_match": True})
    return summaries


def balanced_fano_enumeration():
    """All 3^7 balanced Fano literal-sign choices, no Monte Carlo estimates."""
    n, v = 7, 1
    triples = triple_list(n)
    occurrences = [[] for _ in range(n + 1)]
    for ci, triple in enumerate(triples):
        for pos, variable in enumerate(triple):
            occurrences[variable].append((ci, pos))
    a, b, c = 2, 4, 6
    lifts = [tuple(sorted(triple)) for triple in (
        (a, b, c), (a, b ^ v, c ^ v), (a ^ v, b, c ^ v), (a ^ v, b ^ v, c))]
    lookup = {triple: i for i, triple in enumerate(triples)}
    total = np.zeros((3, 3), dtype=np.int64)
    total_square = np.zeros((3, 3), dtype=np.int64)
    active = product_sum = cases = 0
    for choices in itertools.product(range(3), repeat=7):
        signs = [[-1] * 3 for _ in triples]
        for variable, choice in enumerate(choices, 1):
            ci, pos = occurrences[variable][choice]
            signs[ci][pos] = 1
        products = [math.prod(row) for row in signs]
        assert math.prod(products) == 1
        weights = [products[lookup[triple]] for triple in lifts]
        X = triangle(weights)
        total += X
        total_square += X @ X
        local_product = math.prod(weights)
        product_sum += local_product
        active += int(local_product == 1)
        cases += 1
    assert cases == 2187
    assert Fraction(int(total[0, 1]), cases) == Fraction(-1, 3 ** 5)
    assert Fraction(product_sum, cases) == Fraction(1, 3 ** 6)
    assert Fraction(active, cases) == Fraction(365, 729)
    return {"balanced_literal_configurations": cases, "active_cases": active,
            "active_probability_exact": str(Fraction(active, cases)),
            "sum_X": total.tolist(), "sum_X_squared": total_square.tolist(),
            "mean_off_diagonal_exact": str(Fraction(int(total[0, 1]), cases)),
            "four_lift_product_mean_exact": str(Fraction(product_sum, cases)),
            "all_original_clause_product_parity": 1,
            "iid_zero_mean_assumption_fails": True}


def run(args):
    start = time.perf_counter()
    path = Path(args.probe).resolve()
    spec = importlib.util.spec_from_file_location("triangle_audit_probe", path)
    probe = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(probe)
    local = local_enumeration()
    records = []
    for t in (3, 4, 5, 6):
        n = (1 << t) - 1
        triples = triple_list(n)
        for seed in (1729, 20261205):
            rng = random.Random(seed)
            products = [rng.choice((-1, 1)) for _ in triples]
            T = T_from_products(n, triples, products)
            records.append({"t": t, "n": n, "model": "iid_clause_products", "seed": seed,
                            "blocks": reconstruct(probe, n, triples, products, T)})
            data = probe.instance(t, seed)
            records.append({"t": t, "n": n, "model": "balanced_literal_signs", "seed": seed,
                            "blocks": reconstruct(probe, n, data[1], data[-1], data[5])})
    balanced = balanced_fano_enumeration()
    payload = {"schema_version": 1, "source_sha256": hashlib.sha256(Path(__file__).read_bytes()).hexdigest(),
               "probe_source_sha256": hashlib.sha256(path.read_bytes()).hexdigest(),
               "local_sign_enumeration": local, "block_reconstructions": records,
               "blocks_checked": sum(len(row["blocks"]) for row in records),
               "balanced_fano_enumeration": balanced,
               "elapsed_seconds": time.perf_counter() - start,
               "scope": "Deterministic decomposition valid for all signs; iid probability bound not transferred to balanced generator."}
    Path(args.output).write_text(json.dumps(payload, indent=2) + "\n")
    print(json.dumps({"blocks_checked": payload["blocks_checked"], "local_patterns": 16,
                      "balanced_fano": balanced, "elapsed_seconds": payload["elapsed_seconds"]}, indent=2))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--probe", default=str(Path(__file__).resolve().parent.parent / "pnp_algebra" / "spectral_probe.py"))
    parser.add_argument("--output", default="triangle-audit-results.json")
    run(parser.parse_args())
