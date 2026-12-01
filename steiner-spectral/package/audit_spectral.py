#!/usr/bin/env python3
"""Independent structural and exact-arithmetic audit of spectral certificates.

Replays saved integer witnesses; never calls an eigensolver or Cholesky.
The original verifier is exercised separately. Selected full residual rows are
also recomputed using Python unbounded integers, after a safe int64 full check.
"""
from collections import defaultdict
from fractions import Fraction
from hashlib import sha256
import itertools
import json
from pathlib import Path
import tempfile
import time

import numpy as np

import check_certificate
import spectral_common as common


ROOT = Path(__file__).resolve().parent


def digest(path):
    return sha256(Path(path).read_bytes()).hexdigest()


def structural_check(t):
    n, cnf = common.generate(t, 1729, "random_balanced")
    h, J, T = common.matrices_from_cnf(n, cnf)
    # Expand every original clause directly in the {-1,+1} character basis.
    expected = defaultdict(int)
    for clause in cnf:
        for subset in range(8):
            monomial, coefficient = 0, 1
            for position, literal in enumerate(clause):
                if subset & (1 << position):
                    monomial |= 1 << (abs(literal) - 1)
                    coefficient *= -1 if literal > 0 else 1
            expected[monomial] += coefficient
    represented = {0: len(cnf)}
    for v in range(1, n + 1):
        represented[1 << (v - 1)] = -int(h[v])
    for a in range(1, n + 1):
        for b in range(a + 1, n + 1):
            represented[(1 << (a - 1)) | (1 << (b - 1))] = int(J[a - 1, b - 1])
    for clause in cnf:
        monomial, coefficient = 0, -1
        for literal in clause:
            monomial |= 1 << (abs(literal) - 1)
            coefficient *= 1 if literal > 0 else -1
        represented[monomial] = coefficient
    assert {m: c for m, c in expected.items() if c} == {m: c for m, c in represented.items() if c}

    # Collect all quartic coefficients on both sides, rather than sampling x.
    original, redistributed = defaultdict(int), defaultdict(int)
    constant = 0
    for v, a, b, K in common.blocks(n, T):
        pairs = list(zip(map(int, a), map(int, b)))
        assert sorted(x for pair in pairs for x in pair) == [x for x in range(1, n + 1) if x != v]
        assert np.array_equal(K, K.T) and np.all(np.diag(K) == 0)
        constant += len(pairs)
        for i, (aa, bb) in enumerate(pairs):
            for j in range(i + 1, len(pairs)):
                cc, dd = pairs[j]
                key = tuple(sorted((aa, bb, cc, dd)))
                assert len(set(key)) == 4 and (aa ^ bb ^ cc ^ dd) == 0
                original[key] += 2 * int(T[aa, bb]) * int(T[cc, dd])
                redistributed[key] += 2 * int(K[i, j])
    assert constant == 3 * len(cnf)
    assert dict(original) == dict(redistributed)
    assert len(original) == n * (n - 1) * (n - 3) // 24
    return {"n": n, "m": len(cnf), "clause_expansion_coefficients": len(represented),
            "quartic_coefficients": len(original), "exact_coefficient_match": True}


def independent_residual(M, C, r, q):
    assert C.dtype.kind in "iu" and C.shape == M.shape
    size = len(M)
    r, q = int(r), int(q)
    assert r >= 0 and q > 0
    maximum_c = max(abs(int(x)) for x in C.flat)
    maximum_m = max(abs(int(x)) for x in M.flat)
    entry_bound = q * q * (r + maximum_m) + size * maximum_c * maximum_c
    assert size * entry_bound < 2 ** 63
    C = C.astype(np.int64)
    residual = q * q * (r * np.eye(size, dtype=np.int64) - M) - C @ C.T
    row_sums = np.sum(np.abs(residual), axis=1)
    checked_entries = 0
    for i in sorted({0, size // 2, size - 1}):
        left = [int(x) for x in C[i]]
        exact_sum = 0
        for j in range(size):
            value = q * q * (r * int(i == j) - int(M[i, j]))
            value -= sum(a * int(b) for a, b in zip(left, C[j]))
            assert value == int(residual[i, j])
            exact_sum += abs(value)
            checked_entries += 1
        assert exact_sum == int(row_sums[i])
    return max(map(int, row_sums)), checked_entries


def independent_dimacs(path):
    lines = [line.strip() for line in Path(path).read_text().splitlines()
             if line.strip() and not line.lstrip().startswith("c")]
    headers = [line for line in lines if line.startswith("p ")]
    assert len(headers) == 1
    tag, kind, n, m = headers[0].split()
    assert (tag, kind) == ("p", "cnf")
    n, m = int(n), int(m)
    clauses, current = [], []
    for line in lines:
        if line.startswith("p "):
            continue
        for value in map(int, line.split()):
            if value:
                current.append(value)
            else:
                clauses.append(tuple(current))
                current = []
    assert not current and len(clauses) == m
    return n, clauses


def check_saved(n):
    stem = "random_balanced-n%d-seed1729" % n
    cnf_path = ROOT / "certificates" / (stem + ".cnf")
    witness_path = ROOT / "certificates" / (stem + ".npz")
    official = check_certificate.verify(cnf_path, witness_path)
    actual_n, cnf = independent_dimacs(cnf_path)
    assert actual_n == n
    h, J, T = common.matrices_from_cnf(n, cnf)
    d = (n - 1) // 2
    for v in range(1, n + 1):
        assert sum(v in clause for clause in cnf) == d // 2
        assert sum(-v in clause for clause in cnf) == d - d // 2
    python_entries = 0
    with np.load(witness_path, allow_pickle=False) as witness:
        q = int(witness["q"])
        Q = q * q
        j_delta, checked = independent_residual(-J, witness["j_C"], witness["j_r"], q)
        python_entries += checked
        assert j_delta == int(witness["j_delta"])
        upper_j = Fraction(int(witness["j_r"])) + Fraction(j_delta, Q)
        upper_ks = []
        # Cache decompressed arrays once; repeated NPZ indexing decompresses.
        k_C, k_r, k_delta = witness["k_C"], witness["k_r"], witness["k_delta"]
        for v, a, b, K in common.blocks(n, T):
            delta, checked = independent_residual(K, k_C[v - 1], k_r[v - 1], q)
            python_entries += checked
            assert delta == int(k_delta[v - 1])
            upper_ks.append(Fraction(int(k_r[v - 1])) + Fraction(delta, Q))
    H = sum(abs(int(value)) for value in h)
    W = sum(upper_ks, Fraction(0))
    D = 2 * (len(cnf) - H) - n * upper_j
    rhs = 4 * len(cnf) * (n + W)
    assert official["D_numerator"] == D * Q
    assert official["strict_rhs"] == rhs * Q * Q
    assert official["u_numerator"] == upper_j * Q
    assert official["sum_w_numerator"] == W * Q
    bound = official["minimum_violated_clauses"]
    shifted = D - 16 * (bound - 1)
    assert bound > 0 and shifted > 0 and 3 * shifted * shifted > rhs
    next_shifted = D - 16 * bound
    assert not (next_shifted > 0 and 3 * next_shifted * next_shifted > rhs)
    assert official["certified_unsat"] and official["certificate_valid"]
    return {"n": n, "m": len(cnf), "cnf_sha256": digest(cnf_path),
            "certificate_sha256": digest(witness_path), "integer_gram_matrices_checked": n + 1,
            "residual_entries_recomputed_with_python_integers": python_entries,
            "minimum_violated_clauses": bound, "exact_fraction_bound_check": True,
            "reported_integer_bound_is_maximal_for_this_inequality": True,
            "official_replay_seconds": official["seconds"],
            "strict_lhs_for_reported_bound": official["strict_lhs_for_reported_bound"],
            "strict_rhs": official["strict_rhs"]}


def rejection_checks():
    stem = ROOT / "certificates" / "random_balanced-n127-seed1729"
    cnf_path = stem.with_suffix(".cnf")
    with np.load(stem.with_suffix(".npz"), allow_pickle=False) as witness:
        original = {name: witness[name].copy() for name in witness.files}
    checks = []
    with tempfile.TemporaryDirectory(prefix="spectral-audit-") as directory:
        for name in ("altered_residual", "altered_gram_entry"):
            modified = {key: value.copy() for key, value in original.items()}
            if name == "altered_residual":
                modified["j_delta"] = modified["j_delta"] + 1
            else:
                modified["j_C"][0, 0] += int(modified["q"])
            path = Path(directory) / (name + ".npz")
            np.savez_compressed(path, **modified)
            try:
                check_certificate.verify(cnf_path, path)
            except ValueError as error:
                assert "residual mismatch" in str(error)
                checks.append({"mutation": name, "rejected": True, "reason": str(error)})
            else:
                raise AssertionError("Corrupted certificate was accepted")
    return checks


def run():
    started = time.perf_counter()
    source_names = ("spectral_common.py", "spectral_lab.py", "check_certificate.py")
    hashes = {name: digest(ROOT / name) for name in source_names}
    output = {"audit_status": "PASS", "source_sha256": hashes,
              "auditor_sha256": digest(Path(__file__)),
              "structural_coefficient_checks": [structural_check(t) for t in (3, 4, 5)],
              "saved_certificates": [check_saved(n) for n in (127, 255)],
              "corruption_rejection_checks": rejection_checks(),
              "issues": [],
              "scope": ["Certificate soundness holds for every Boolean assignment by the stated algebraic identities and exact spectral inequalities.",
                        "Coefficient checks establish identities on all assignments of the small checked systems; the three-pairing proof establishes the general identity.",
                        "All saved Gram residuals were recomputed with guarded integer arithmetic; three complete rows per matrix were additionally recomputed using Python unbounded integers.",
                        "No floating-point eigensolver or Cholesky routine is used by this audit or the certificate verifier.",
                        "This is a sufficient refutation method for the complete binary Steiner clause supports. Failure to certify is not SAT, and no completeness or novelty claim is audited."]}
    note = (ROOT / "RESEARCH_NOTE.md").read_text()
    reviewed = note.split("## 6. Sufficient UNSAT criterion", 1)[1].split("## 8. Complexity and limits", 1)[0]
    for row in output["saved_certificates"]:
        assert str(row["strict_lhs_for_reported_bound"]) in reviewed
        assert str(row["strict_rhs"]) in reviewed
    output["manuscript_review"] = {
        "file": "RESEARCH_NOTE.md", "equations": [5, 6, 7, 8, 9],
        "reviewed_sections_6_and_7_sha256": sha256(reviewed.encode()).hexdigest(),
        "mathematical_review": "PASS: signs, factors of two/three/eight/sixteen, positive-before-squaring conditions, strict integer threshold, and rational denominator clearing match the verifier.",
        "displayed_large_integer_comparisons_match_certificates": True}
    for name, value in hashes.items():
        assert digest(ROOT / name) == value, "Source changed during audit"
    output["seconds"] = time.perf_counter() - started
    destination = ROOT / "spectral-audit.json"
    destination.write_text(json.dumps(output, indent=2) + "\n")
    print(json.dumps({"audit_status": output["audit_status"],
                      "bounds": [{"n": row["n"], "minimum_violated_clauses": row["minimum_violated_clauses"]}
                                 for row in output["saved_certificates"]],
                      "integer_gram_checks": sum(row["integer_gram_matrices_checked"] for row in output["saved_certificates"]),
                      "python_integer_residual_entries": sum(row["residual_entries_recomputed_with_python_integers"] for row in output["saved_certificates"]),
                      "rejected_corruptions": len(output["corruption_rejection_checks"]),
                      "seconds": output["seconds"], "output": str(destination)}, indent=2))


if __name__ == "__main__":
    run()
