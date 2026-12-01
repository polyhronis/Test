#!/usr/bin/env python3
"""Produce sufficient spectral UNSAT certificates for binary Steiner CNFs.

This is an experimental specialization of known spectral refutation ideas.
It does not claim completeness, a general SAT algorithm, or certified novelty.
"""
import argparse
import hashlib
import itertools
import json
import math
from pathlib import Path
import random
import time

import numpy as np

from spectral_common import (blocks, dimacs, exact_residual, final_bound,
                             generate, matrices_from_cnf)


def propose_gram(M, q):
    numerical = float(np.linalg.eigvalsh(M.astype(float))[-1])
    r = max(1, int(math.ceil(numerical + 1e-8)))
    while True:
        try:
            L = np.linalg.cholesky(r * np.eye(len(M)) - M)
            break
        except np.linalg.LinAlgError:
            r += 1
    C = np.rint(q * L).astype(np.int64)
    delta = exact_residual(M, C, r, q)
    return C, r, delta, numerical


def check_identities(n, cnf, h, J, T, samples=4):
    rng = random.Random(811)
    bl = list(blocks(n, T))
    assignments = (itertools.product((-1, 1), repeat=n) if n <= 7 else
                   ([rng.choice((-1, 1)) for _ in range(n)] for _ in range(samples)))
    count = 0
    satisfiable = False
    for assignment in assignments:
        x = np.array([0, *assignment], dtype=np.int64)
        cubic = sum(math.prod(1 if lit > 0 else -1 for lit in clause)
                    * math.prod(int(x[abs(lit)]) for lit in clause) for clause in cnf)
        violations = sum(all(int(x[abs(lit)]) * (1 if lit > 0 else -1) == -1
                             for lit in clause) for clause in cnf)
        satisfiable |= violations == 0
        expansion = len(cnf) - int(h @ x) + int(x[1:] @ J @ x[1:]) // 2 - cubic
        if expansion != 8 * violations:
            raise AssertionError("Clause-violation identity failed")
        sum_l2, quartic, three_cubic = 0, 0, 0
        for v, a, b, K in bl:
            z = x[a] * x[b]
            lv = int(T[a, b] @ z)
            sum_l2 += lv * lv
            three_cubic += int(x[v]) * lv
            quartic += int(z @ K @ z)
        if three_cubic != 3 * cubic or sum_l2 != 3 * len(cnf) + quartic:
            raise AssertionError("Cubic/quartic identity failed")
        count += 1
    return {"assignment_identity_checks": count,
            "exhaustive_truth_status": ("SAT" if satisfiable else "UNSAT") if n <= 7 else None}


def run(t, seed, mode, export_dir=None):
    start = time.monotonic()
    n, cnf = generate(t, seed, mode)
    h, J, T = matrices_from_cnf(n, cnf)
    raw = dimacs(n, cnf).encode()
    digest = hashlib.sha256(raw).hexdigest()
    identity = check_identities(n, cnf, h, J, T) if n <= 31 else {}
    q = 1 << 18
    j_C, j_r, j_delta, j_numeric = propose_gram(-J, q)
    k_Cs, k_rs, k_deltas = [], [], []
    max_k_numeric = -math.inf
    for v, a, b, K in blocks(n, T):
        C, r, delta, numerical = propose_gram(K, q)
        k_Cs.append(C)
        k_rs.append(r)
        k_deltas.append(delta)
        max_k_numeric = max(max_k_numeric, numerical)
    H = int(np.sum(np.abs(h)))
    result = {"t": t, "n": n, "m": len(cnf), "seed": seed, "mode": mode,
              "cnf_sha256": digest, "linear_H": H, **identity,
              "known_all_true_witness_verified": all(any(lit > 0 for lit in c) for c in cnf),
              **final_bound(n, len(cnf), H, q, j_r, j_delta, k_rs, k_deltas),
              "numerical_eigenvalues_used_only_to_propose_witness": {
                  "minus_J": j_numeric, "max_K": max_k_numeric}}
    if result["certified_unsat"] and result["known_all_true_witness_verified"]:
        raise AssertionError("Certificate contradicts verified satisfying witness")
    if export_dir is not None:
        export_dir = Path(export_dir)
        export_dir.mkdir(parents=True, exist_ok=True)
        stem = "%s-n%d-seed%d" % (mode, n, seed)
        cnf_path = export_dir / (stem + ".cnf")
        cert_path = export_dir / (stem + ".npz")
        cnf_path.write_bytes(raw)
        # The checker recomputes all residuals; stored deltas are only cross-checks.
        np.savez_compressed(cert_path, version=np.array(1, dtype=np.int64),
                            cnf_sha256=np.array(digest), q=np.array(q, dtype=np.int64),
                            j_C=j_C, j_r=np.array(j_r, dtype=np.int64),
                            j_delta=np.array(j_delta, dtype=np.int64),
                            k_C=np.stack(k_Cs),
                            k_r=np.array(k_rs, dtype=np.int64),
                            k_delta=np.array(k_deltas, dtype=np.int64))
        result["cnf_file"] = str(cnf_path)
        result["certificate_file"] = str(cert_path)
        result["certificate_bytes"] = cert_path.stat().st_size
    result["seconds"] = time.monotonic() - start
    return result


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--t", type=int, nargs="+", default=[7, 8])
    ap.add_argument("--seed", type=int, nargs="+", default=[1729])
    ap.add_argument("--mode", choices=["random_balanced", "lexical_balanced",
                                        "balanced_planted", "all_positive"],
                    nargs="+", default=["random_balanced"])
    ap.add_argument("--export-dir", type=Path)
    ap.add_argument("--results", type=Path)
    args = ap.parse_args()
    results = []
    for t, seed, mode in itertools.product(args.t, args.seed, args.mode):
        result = run(t, seed, mode, args.export_dir)
        results.append(result)
        print(json.dumps(result), flush=True)
    if args.results:
        args.results.write_text(json.dumps(results, indent=2) + "\n")


if __name__ == "__main__":
    main()
