#!/usr/bin/env python3
"""Replay a spectral certificate using integer arithmetic only.

No floating-point eigenvalue, Cholesky, SAT search, or random generation is used.
"""
import argparse
import hashlib
import json
from pathlib import Path
import time

import numpy as np

from spectral_common import (blocks, exact_residual, final_bound,
                             matrices_from_cnf, read_dimacs)


def verify(cnf_path, certificate_path):
    start = time.monotonic()
    digest = hashlib.sha256(Path(cnf_path).read_bytes()).hexdigest()
    n, cnf = read_dimacs(cnf_path)
    h, J, T = matrices_from_cnf(n, cnf)
    d = (n - 1) // 2
    with np.load(certificate_path, allow_pickle=False) as certificate:
        if int(certificate["version"]) != 1 or str(certificate["cnf_sha256"]) != digest:
            raise ValueError("Wrong certificate version or CNF hash")
        q = int(certificate["q"])
        j_r = int(certificate["j_r"])
        j_delta = exact_residual(-J, certificate["j_C"], j_r, q)
        if j_delta != int(certificate["j_delta"]):
            raise ValueError("J residual mismatch")
        k_C, k_r, k_delta = certificate["k_C"], certificate["k_r"], certificate["k_delta"]
        if k_C.shape != (n, d, d) or k_r.shape != (n,) or k_delta.shape != (n,):
            raise ValueError("K certificate dimensions do not match the CNF")
        checked_deltas = []
        for v, a, b, K in blocks(n, T):
            delta = exact_residual(K, k_C[v - 1], int(k_r[v - 1]), q)
            if delta != int(k_delta[v - 1]):
                raise ValueError("K residual mismatch")
            checked_deltas.append(delta)
        H = int(np.sum(np.abs(h)))
        bound = final_bound(n, len(cnf), H, q, j_r, j_delta, k_r, checked_deltas)
    return {"certificate_valid": True, "cnf_sha256": digest, "n": n, "m": len(cnf),
            "integer_gram_checks": n + 1, "linear_H": H, **bound,
            "seconds": time.monotonic() - start}


if __name__ == "__main__":
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("cnf", type=Path)
    ap.add_argument("certificate", type=Path)
    args = ap.parse_args()
    print(json.dumps(verify(args.cnf, args.certificate), indent=2))
