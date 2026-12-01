#!/usr/bin/env python3
"""Exact compact-CNF SAT elimination control, not a novel SAT algorithm.

Davis-Putnam resolution elimination with tautology deletion, strict
subsumption, unit propagation, two pivot orders, and witness reconstruction.
This tests whether the previous sparse-polynomial blowup is representation
specific. Resource exhaustion is UNKNOWN, never UNSAT.
"""

import argparse
import hashlib
import importlib.util
import itertools
import json
import random
import sys
import time
from collections import Counter
from dataclasses import dataclass, field
from datetime import datetime, timezone
from pathlib import Path


class Exhausted(Exception):
    pass


@dataclass
class Work:
    limit: int = 2_000_000
    seconds: float = 3.0
    clause_limit: int = 50_000
    started: float = field(default_factory=time.perf_counter)
    work_operations: int = 0
    resolution_pairs: int = 0
    subsumption_tests: int = 0
    clause_scans: int = 0
    literal_visits: int = 0
    tautological_resolvents: int = 0
    subsumed_clauses: int = 0
    unit_variables: int = 0
    max_clauses: int = 0
    max_literal_occurrences: int = 0
    max_clause_width: int = 0

    def tick(self, kind):
        if self.work_operations >= self.limit:
            raise Exhausted("work_limit")
        self.work_operations += 1
        setattr(self, kind, getattr(self, kind) + 1)
        if self.work_operations % 1024 == 0:
            self.check_time()

    def check_time(self):
        if time.perf_counter() - self.started >= self.seconds:
            raise Exhausted("time_limit")

    def observe(self, clauses):
        self.max_clauses = max(self.max_clauses, len(clauses))
        if len(clauses) > self.clause_limit:
            raise Exhausted("clause_limit")
        widths = [(p | n).bit_count() for p, n in clauses]
        self.max_literal_occurrences = max(self.max_literal_occurrences, sum(widths))
        self.max_clause_width = max(self.max_clause_width, max(widths, default=0))

    def metrics(self):
        return {key: value for key, value in vars(self).items() if key not in ("limit", "seconds", "clause_limit", "started")}


def encode(cnf):
    clauses = set()
    for clause in cnf:
        p = n = 0
        for literal in clause:
            if literal > 0:
                p |= 1 << (literal - 1)
            else:
                n |= 1 << (-literal - 1)
        if not p & n:
            clauses.add((p, n))
    return clauses


def truth(clauses, assignment):
    return all((p & assignment) or (n & ~assignment) for p, n in clauses)


def literals(clause):
    p, n = clause
    while p:
        bit = p & -p
        yield (bit, True)
        p ^= bit
    while n:
        bit = n & -n
        yield (bit, False)
        n ^= bit


def subsume(clauses, work):
    if (0, 0) in clauses:
        return {(0, 0)}
    work.observe(clauses)
    frequency = Counter(literal for clause in clauses for literal in literals(clause))
    kept = set()
    index = {}
    for p, n in sorted(clauses, key=lambda c: ((c[0] | c[1]).bit_count(), c)):
        work.tick("clause_scans")
        width = (p | n).bit_count()
        present = tuple(literals((p, n)))
        redundant = False
        for literal in present:
            work.tick("literal_visits")
            for ap, an, awidth in index.get(literal, ()):
                if awidth >= width:
                    continue  # equal-width duplicates were already removed by set()
                work.tick("subsumption_tests")
                if ap & p == ap and an & n == an:
                    redundant = True
                    break
            if redundant:
                break
        if redundant:
            work.subsumed_clauses += 1
        else:
            kept.add((p, n))
            anchor = min(present, key=lambda literal: (frequency[literal], literal))
            index.setdefault(anchor, []).append((p, n, width))
    return kept


def propagate_units(clauses, work, history):
    while True:
        work.check_time()
        if (0, 0) in clauses:
            return {(0, 0)}
        yes = no = 0
        for p, n in clauses:
            work.tick("clause_scans")
            if (p | n).bit_count() == 1:
                yes |= p
                no |= n
        if yes & no:
            return {(0, 0)}
        if not yes and not no:
            return clauses
        for bit, value in literals((yes, no)):
            history.append(("unit", bit, value))
            work.unit_variables += 1
        reduced = set()
        for p, n in clauses:
            work.tick("clause_scans")
            if p & yes or n & no:
                continue
            reduced.add((p & ~no, n & ~yes))
        clauses = reduced


def pivot(clauses, order, work):
    counts = {}
    for clause in clauses:
        work.tick("clause_scans")
        for bit, positive in literals(clause):
            work.tick("literal_visits")
            counts.setdefault(bit, [0, 0])[0 if positive else 1] += 1
    if order == "numeric":
        return min(counts), counts
    return min(counts, key=lambda bit: (counts[bit][0] * counts[bit][1],
                                       sum(counts[bit]), bit)), counts


def eliminate_once(clauses, bit, work):
    positive, negative, rest = [], [], set()
    for p, n in clauses:
        work.tick("clause_scans")
        if p & bit:
            positive.append((p ^ bit, n))
        elif n & bit:
            negative.append((p, n ^ bit))
        else:
            rest.add((p, n))
    resolvents = set()
    combined = rest.copy()
    before_tautologies = work.tautological_resolvents
    for ap, an in positive:
        for bp, bn in negative:
            work.tick("resolution_pairs")
            p, n = ap | bp, an | bn
            if p & n:
                work.tautological_resolvents += 1
            else:
                resolvents.add((p, n))
                combined.add((p, n))
                work.max_clauses = max(work.max_clauses, len(combined))
                work.max_clause_width = max(work.max_clause_width, (p | n).bit_count())
                if len(combined) > work.clause_limit:
                    raise Exhausted("clause_limit")
                if (p, n) == (0, 0):
                    return {(0, 0)}, positive, negative, {"raw_pairs": len(positive) * len(negative), "distinct_resolvents": len(resolvents), "tautologies": work.tautological_resolvents - before_tautologies}
    work.observe(combined)
    reduced = subsume(combined, work)
    return reduced, positive, negative, {"raw_pairs": len(positive) * len(negative),
                                         "distinct_resolvents": len(resolvents),
                                         "tautologies": work.tautological_resolvents - before_tautologies}


def solve(cnf, nvars, order="min_product", work_limit=2_000_000, seconds=3.0):
    work = Work(work_limit, seconds)
    history, trace = [], []
    model = None
    stop_reason = ""
    status = "UNKNOWN"
    try:
        work.check_time()
        clauses = subsume(encode(cnf), work)
        while clauses and (0, 0) not in clauses:
            clauses = propagate_units(clauses, work, history)
            if not clauses or (0, 0) in clauses:
                break
            bit, counts = pivot(clauses, order, work)
            old_size = len(clauses)
            clauses, positive, negative, stats = eliminate_once(clauses, bit, work)
            history.append(("pivot", bit, positive, negative))
            trace.append({"variable": bit.bit_length(), "positive_clauses": counts[bit][0],
                          "negative_clauses": counts[bit][1], "before_clauses": old_size,
                          "after_clauses": len(clauses), **stats})
        if (0, 0) in clauses:
            status = "UNSAT"
        else:
            assignment = 0
            for event in reversed(history):
                if event[0] == "unit":
                    _, bit, value = event
                else:
                    _, bit, positive, negative = event
                    value = not truth(positive, assignment)
                    assert not value or truth(negative, assignment)
                assignment = assignment | bit if value else assignment & ~bit
            assert truth(encode(cnf), assignment)
            model = [bool(assignment & (1 << i)) for i in range(nvars)]
            status = "SAT"
    except Exhausted as exc:
        stop_reason = str(exc)
    return {"status": status, "stop_reason": stop_reason, "censored": bool(stop_reason),
            "model": model, "witness_verified": status == "SAT" if model is not None else None,
            "order": order, "trace": trace, "elapsed_seconds": time.perf_counter() - work.started,
            **work.metrics()}


def triples(t):
    n = 2 ** t - 1
    return n, tuple((a, b, a ^ b) for a in range(1, n + 1)
                    for b in range(a + 1, n + 1) if a ^ b > b)


def balanced(cnf, n, seed=None):
    degree = (n - 1) // 2
    selected = {}
    rng = random.Random(seed)
    for variable in range(1, n + 1):
        incident = [i for i, clause in enumerate(cnf) if variable in clause]
        selected[variable] = set(incident[:degree // 2] if seed is None else rng.sample(incident, degree // 2))
    return tuple(tuple(variable if i in selected[variable] else -variable for variable in clause)
                 for i, clause in enumerate(cnf))


def first_bucket_checks(cnf, n):
    clauses = encode(cnf)
    rows = []
    for variable in range(1, n + 1):
        bit = 1 << (variable - 1)
        projected, positives, negatives, stats = eliminate_once(clauses, bit, Work())
        p, q = len(positives), len(negatives)
        assert stats["tautologies"] == 0
        assert stats["distinct_resolvents"] == p * q
        assert len(projected) == len(clauses) - p - q + p * q
        rows.append({"variable": variable, "positive": p, "negative": q,
                     "resolvent_clauses": p * q, "global_clauses_after": len(projected),
                     "sat_polynomial_support_lower_bound_derived": (2 ** p - 1) * (2 ** q - 1)})
    return rows


def tests():
    clauses = [tuple(lit for lit in (a, 2 * b) if lit)
               for a, b in itertools.product((0, -1, 1), repeat=2) if a or b]
    projected_checks = 0
    for mask in range(256):
        cnf = tuple(clause for i, clause in enumerate(clauses) if mask & (1 << i))
        encoded = encode(cnf)
        exists = any(truth(encoded, assignment) for assignment in range(4))
        for order in ("numeric", "min_product"):
            assert solve(cnf, 2, order)["status"] == ("SAT" if exists else "UNSAT")
        for bit in (1, 2):
            projected, _, _, _ = eliminate_once(encoded, bit, Work())
            for assignment in range(4):
                expected = truth(encoded, assignment & ~bit) or truth(encoded, assignment | bit)
                assert truth(projected, assignment) == expected
                projected_checks += 1
    assert solve(((1, 2),), 2, work_limit=0)["status"] == "UNKNOWN"
    assert solve(((),), 2)["status"] == "UNSAT"
    assert solve((), 2)["status"] == "SAT"
    return {"status": "PASS", "two_variable_formulas": 256, "whole_solver_orders": 2,
            "pointwise_projection_checks": projected_checks}


def load_oracle(path):
    spec = importlib.util.spec_from_file_location("compact_dpll_oracle", path)
    module = importlib.util.module_from_spec(spec)
    sys.modules[spec.name] = module
    spec.loader.exec_module(module)
    return module


def run(args):
    start = time.perf_counter()
    test_result = tests()
    oracle_path = Path(args.oracle).resolve()
    oracle = load_oracle(oracle_path)
    instances, records = [], []
    for t in (3, 4, 5, 6):
        n, unsigned = triples(t)
        for variant, seed in (("original_balanced", None), ("shuffled_balanced", args.seed + t)):
            cnf = balanced(unsigned, n, seed)
            instance_id = f"steiner_n{n}_{variant}"
            first = first_bucket_checks(cnf, n)
            encoded = encode(cnf)
            full_count = sum(truth(encoded, assignment) for assignment in range(1 << n)) if n <= 15 else None
            dpll = oracle.solve_exact(cnf, n, max_literal_checks=2_000_000, max_seconds=3.0)
            if dpll["status"] == "SAT":
                assert oracle.verify(cnf, n, dpll["model"])["valid"]
            instances.append({"instance_id": instance_id, "nvars": n, "nclauses": len(cnf),
                              "cnf": cnf, "seed": seed, "first_bucket_checks": first,
                              "full_count_oracle": full_count, "dpll_oracle": dpll,
                              "input_sha256": hashlib.sha256(json.dumps(cnf, separators=(",", ":")).encode()).hexdigest()})
            for order in ("numeric", "min_product"):
                result = solve(cnf, n, order, args.work_limit, args.seconds)
                if result["status"] in ("SAT", "UNSAT"):
                    if full_count is not None:
                        assert result["status"] == ("SAT" if full_count else "UNSAT")
                    if dpll["status"] != "UNKNOWN":
                        assert result["status"] == dpll["status"]
                records.append({"instance_id": instance_id, "nvars": n, "nclauses": len(cnf), **result})
                print(f"{instance_id} {order}: {result['status']} work={result['work_operations']} max_clauses={result['max_clauses']}", flush=True)
    payload = {"schema_version": 1, "created_utc": datetime.now(timezone.utc).isoformat(),
               "source_sha256": hashlib.sha256(Path(__file__).read_bytes()).hexdigest(),
               "oracle_source_sha256": hashlib.sha256(oracle_path.read_bytes()).hexdigest(),
               "config": vars(args), "tests": test_result, "instances": instances, "records": records,
               "elapsed_seconds": time.perf_counter() - start,
               "notes": [
                   "This is a compact-representation control implementing established Davis-Putnam elimination, not a claim of algorithmic novelty.",
                   "A first Steiner bucket with p positive and q negative clauses creates exactly pq width-4 resolvents. The script verifies this for every first variable and both signings.",
                   "A derived sparse-polynomial support lower bound is displayed only as a representation comparison, not as measured materialized polynomial size.",
                   "Strict subsumption removes supersets, and unit propagation eliminates forced variables; these preserve existential satisfiability.",
                   "SAT witnesses are reconstructed by reversing elimination and unit assignments, then checked against the original formula.",
                   "UNKNOWN is a resource limit, never UNSAT. The work counter includes resolution-pair attempts, subsumption tests, clause scans, and literal visits; it is not a full bit-operation count.",
                   "No universal polynomial bound follows. Later resolvent growth and subsumption cost can still be large; circuit sharing/factoring would need its own proved bound.",
               ]}
    Path(args.output).write_text(json.dumps(payload, indent=2) + "\n")
    print(json.dumps({"runs": len(records), "elapsed_seconds": payload["elapsed_seconds"]}))
    return payload


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", default="results.json")
    parser.add_argument("--seed", type=int, default=20261204)
    parser.add_argument("--work-limit", type=int, default=2_000_000)
    parser.add_argument("--seconds", type=float, default=3.0)
    parser.add_argument("--oracle", default=str(Path(__file__).resolve().parent.parent / "pnp_experiment" / "sat_lab.py"))
    run(parser.parse_args())
