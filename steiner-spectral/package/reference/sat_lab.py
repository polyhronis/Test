#!/usr/bin/env python3
"""Reproducible SAT experiments. Python 3.10+, standard library only.

This measures particular algorithms on finite inputs. It cannot decide P vs NP.
The main work counter counts each literal inspected in propagation or branching.
Clause scans, assignment slots copied/initialized, nodes, decisions, and oracle
calls are reported separately; literal_checks is NOT a full machine-step count.
Wall-clock budgets include the whole solve, including all backward oracle calls.
"""

from __future__ import annotations

import argparse
import csv
import hashlib
import itertools
import json
import platform
import random
import statistics
import sys
import time
from dataclasses import dataclass, field
from datetime import datetime, timezone
from pathlib import Path

SOLVER_VERSION = "1.0.0"
CNF = tuple[tuple[int, ...], ...]


class BudgetExceeded(Exception):
    pass


@dataclass
class Budget:
    max_literal_checks: int = 2_000_000
    max_seconds: float = 3.0
    started: float = field(default_factory=time.perf_counter)
    literal_checks: int = 0
    clauses_scanned: int = 0
    assignment_slots_copied: int = 0
    nodes: int = 0
    decisions: int = 0
    conflicts: int = 0
    propagation_rounds: int = 0
    queries: int = 0
    local_trials: int = 0

    def check_time(self) -> None:
        if time.perf_counter() - self.started >= self.max_seconds:
            raise BudgetExceeded("time_limit")

    def inspect_literal(self) -> None:
        if self.literal_checks >= self.max_literal_checks:
            raise BudgetExceeded("work_limit")
        self.literal_checks += 1
        if self.literal_checks % 1024 == 0:
            self.check_time()

    def copy_assignment(self, assignment: list[int]) -> list[int]:
        self.assignment_slots_copied += len(assignment)
        return assignment.copy()

    def metrics(self) -> dict:
        return {
            "literal_checks": self.literal_checks,
            "clauses_scanned": self.clauses_scanned,
            "assignment_slots_copied": self.assignment_slots_copied,
            "nodes": self.nodes,
            "decisions": self.decisions,
            "conflicts": self.conflicts,
            "propagation_rounds": self.propagation_rounds,
            "queries": self.queries,
            "local_trials": self.local_trials,
            "elapsed_seconds": time.perf_counter() - self.started,
        }


def verify(cnf: CNF, nvars: int, model: list[bool] | None) -> dict:
    """Independent full-candidate checker; does not use solver propagation."""
    if model is None or len(model) != nvars or any(type(v) is not bool for v in model):
        return {"valid": False, "literal_checks": 0, "clauses_scanned": 0}
    checks = 0
    scanned = 0
    for clause in cnf:
        scanned += 1
        satisfied = False
        for literal in clause:
            checks += 1
            value = model[abs(literal) - 1]
            if (literal > 0 and value) or (literal < 0 and not value):
                satisfied = True
                break
        if not satisfied:
            return {"valid": False, "literal_checks": checks, "clauses_scanned": scanned}
    return {"valid": True, "literal_checks": checks, "clauses_scanned": scanned}


def propagate(cnf: CNF, assignment: list[int], budget: Budget) -> tuple[bool, bool]:
    """Unit propagation only. Return (consistent_so_far, all_clauses_satisfied).

    A consistent return is NOT a certificate that an extension exists.
    Internal assignments use -1=False, 0=unassigned, +1=True.
    """
    while True:
        budget.check_time()
        budget.propagation_rounds += 1
        changed = False
        all_satisfied = True
        for clause in cnf:
            budget.clauses_scanned += 1
            open_count = 0
            last_open = 0
            satisfied = False
            for literal in clause:
                budget.inspect_literal()
                value = assignment[abs(literal)]
                if value == 0:
                    open_count += 1
                    last_open = literal
                elif (literal > 0 and value > 0) or (literal < 0 and value < 0):
                    satisfied = True
                    break
            if satisfied:
                continue
            all_satisfied = False
            if open_count == 0:
                budget.conflicts += 1
                return False, False
            if open_count == 1:
                assignment[abs(last_open)] = 1 if last_open > 0 else -1
                changed = True
        if all_satisfied:
            return True, True
        if not changed:
            return True, False


def _dpll(cnf: CNF, assignment: list[int], budget: Budget) -> list[int] | None:
    budget.check_time()
    budget.nodes += 1
    consistent, complete = propagate(cnf, assignment, budget)
    if not consistent:
        return None
    if complete:
        return assignment

    # Deterministic: lowest-numbered unset variable, False before True.
    # This deliberately simple baseline has no clause learning or pure literals.
    variable = next(i for i in range(1, len(assignment)) if assignment[i] == 0)
    budget.decisions += 1
    for value in (-1, 1):
        branch = budget.copy_assignment(assignment)
        branch[variable] = value
        found = _dpll(cnf, branch, budget)
        if found is not None:
            return found
    return None


def _finish(status: str, model: list[bool] | None, budget: Budget,
            stop_reason: str = "", known_satisfiability: str | None = None) -> dict:
    return {
        "status": status,
        "known_satisfiability": known_satisfiability or (status if status in ("SAT", "UNSAT") else "UNKNOWN"),
        "model": model,
        "stop_reason": stop_reason,
        "censored": status == "UNKNOWN" and bool(stop_reason),
        **budget.metrics(),
    }


def solve_exact(cnf: CNF, nvars: int, assumptions: tuple[int, ...] = (),
                max_literal_checks: int = 2_000_000, max_seconds: float = 3.0,
                budget: Budget | None = None) -> dict:
    """Complete DPLL when allowed to finish; exhaustion returns UNKNOWN.

    Passing a shared budget accumulates work/time across every query. The
    returned metrics are cumulative for that shared budget, not per-call deltas.
    Inputs are trusted normalized CNF tuples using literals in [-nvars,nvars].
    """
    if budget is None:
        budget = Budget(max_literal_checks, max_seconds)
    budget.queries += 1
    try:
        budget.check_time()
        assignment = [0] * (nvars + 1)
        budget.assignment_slots_copied += nvars + 1
        for literal in assumptions:
            # Assumption assignments are counted as inspected input literals.
            budget.inspect_literal()
            variable, value = abs(literal), 1 if literal > 0 else -1
            if assignment[variable] not in (0, value):
                budget.conflicts += 1
                return _finish("UNSAT", None, budget)
            assignment[variable] = value
        found = _dpll(cnf, assignment, budget)
        if found is None:
            return _finish("UNSAT", None, budget)
        budget.assignment_slots_copied += nvars
        model = [found[i] > 0 for i in range(1, nvars + 1)]
        return _finish("SAT", model, budget)
    except BudgetExceeded as exc:
        return _finish("UNKNOWN", None, budget, str(exc))


def solve_backwards(cnf: CNF, nvars: int, max_literal_checks: int = 2_000_000,
                    max_seconds: float = 3.0) -> dict:
    """Build a witness by at most n+1 SAT-decision queries.

    Underlying DPLL witnesses are intentionally discarded: this demonstrates
    the decision-to-search reduction rather than proposing an improvement over
    the direct solver. ALL oracle work shares one budget and is included.
    An UNKNOWN answer is never treated as an UNSAT answer. If construction
    stops after the initial SAT answer, known_satisfiability remains SAT.
    """
    budget = Budget(max_literal_checks, max_seconds)
    first = solve_exact(cnf, nvars, budget=budget)
    if first["status"] != "SAT":
        return _finish(first["status"], None, budget, first["stop_reason"])
    prefix: list[int] = []
    try:
        for variable in range(1, nvars + 1):
            budget.check_time()
            # tuple(prefix) and the concatenated tuple both copy prefix slots.
            budget.assignment_slots_copied += 2 * len(prefix) + 1
            assumptions = tuple(prefix) + (-variable,)
            query = solve_exact(cnf, nvars, assumptions, budget=budget)
            if query["status"] == "UNKNOWN":
                return _finish("UNKNOWN", None, budget, query["stop_reason"], "SAT")
            prefix.append(-variable if query["status"] == "SAT" else variable)
        budget.assignment_slots_copied += nvars
        model = [literal > 0 for literal in prefix]
        return _finish("SAT", model, budget)
    except BudgetExceeded as exc:
        return _finish("UNKNOWN", None, budget, str(exc), "SAT")


def solve_greedy_unit(cnf: CNF, nvars: int, max_literal_checks: int = 2_000_000,
                     max_seconds: float = 3.0) -> dict:
    """Polynomial candidate: false-first, variable-order, unit consistency.

    No backtracking over earlier accepted choices, no pure-literal heuristic.
    STUCK means failure to find a witness, NOT a proof of global UNSAT.
    Without resource caps, this simple implementation performs polynomial work
    in nvars and input_literals, but is incomplete for satisfiable formulas.
    """
    budget = Budget(max_literal_checks, max_seconds)
    assignment = [0] * (nvars + 1)
    budget.assignment_slots_copied += nvars + 1
    try:
        consistent, complete = propagate(cnf, assignment, budget)
        if not consistent:
            return _finish("STUCK", None, budget)
        for variable in range(1, nvars + 1):
            if complete:
                break
            if assignment[variable] != 0:
                continue
            budget.decisions += 1
            accepted = False
            for value in (-1, 1):
                budget.local_trials += 1
                trial = budget.copy_assignment(assignment)
                trial[variable] = value
                consistent, complete = propagate(cnf, trial, budget)
                if consistent:
                    assignment = trial
                    accepted = True
                    break
            if not accepted:
                return _finish("STUCK", None, budget)
        budget.assignment_slots_copied += nvars
        model = [assignment[i] > 0 for i in range(1, nvars + 1)]
        return _finish("SAT", model, budget)
    except BudgetExceeded as exc:
        return _finish("UNKNOWN", None, budget, str(exc))


def exhaustive_oracle(cnf: CNF, nvars: int) -> list[bool] | None:
    """Independent exhaustive ground truth for tiny correctness checks only."""
    for values in itertools.product((False, True), repeat=nvars):
        if all(any(values[abs(lit) - 1] == (lit > 0) for lit in clause) for clause in cnf):
            return list(values)
    return None


def random_3sat(nvars: int, nclauses: int, seed: int) -> CNF:
    rng = random.Random(seed)
    clauses = []
    for _ in range(nclauses):
        variables = rng.sample(range(1, nvars + 1), 3)
        clauses.append(tuple(variable if rng.getrandbits(1) else -variable for variable in variables))
    return tuple(clauses)


def easy_forced_sat(nvars: int, nclauses: int, seed: int) -> CNF:
    rng = random.Random(seed)
    planted = [bool(rng.getrandbits(1)) for _ in range(nvars)]
    clauses = [(i + 1 if value else -(i + 1),) for i, value in enumerate(planted)]
    while len(clauses) < max(nvars, nclauses):
        variables = rng.sample(range(1, nvars + 1), 3)
        clause = tuple(variable if rng.getrandbits(1) else -variable for variable in variables)
        if any(planted[abs(lit) - 1] == (lit > 0) for lit in clause):
            clauses.append(clause)
    return tuple(clauses)


def pigeonhole_cnf(holes: int) -> tuple[CNF, int]:
    pigeons = holes + 1
    variable = lambda pigeon, hole: pigeon * holes + hole + 1
    clauses = [tuple(variable(pigeon, hole) for hole in range(holes)) for pigeon in range(pigeons)]
    for hole in range(holes):
        for p, q in itertools.combinations(range(pigeons), 2):
            clauses.append((-variable(p, hole), -variable(q, hole)))
    return tuple(clauses), pigeons * holes


def trap_cnf() -> CNF:
    return ((1, 2, 3), (1, 2, -3), (1, -2, 3), (1, -2, -3))


def dimacs(cnf: CNF, nvars: int) -> str:
    return f"p cnf {nvars} {len(cnf)}\n" + "".join(" ".join(map(str, clause)) + " 0\n" for clause in cnf)


def read_dimacs(path: Path) -> tuple[CNF, int]:
    nvars = None
    expected_clauses = None
    clauses = []
    current = []
    for line in path.read_text(encoding="utf-8").splitlines():
        line = line.strip()
        if not line or line.startswith("c"):
            continue
        if line.startswith("p"):
            _, kind, n, m = line.split()
            if kind != "cnf":
                raise ValueError("Expected a DIMACS CNF header")
            nvars, expected_clauses = int(n), int(m)
            continue
        for token in line.split():
            literal = int(token)
            if literal == 0:
                clauses.append(tuple(current))
                current = []
            else:
                current.append(literal)
    if nvars is None or current or expected_clauses != len(clauses):
        raise ValueError("Invalid or incomplete DIMACS CNF")
    if any(abs(lit) > nvars for clause in clauses for lit in clause):
        raise ValueError("Literal outside declared variable range")
    return tuple(clauses), nvars


def verification_measurements(cnf: CNF, nvars: int, model: list[bool] | None) -> dict:
    if model is None:
        return {"witness_verified": None, "verifier_literal_checks": None,
                "verifier_seconds": None, "verifier_repeats": 0}
    checked = verify(cnf, nvars, model)
    timings = []
    for _ in range(7):
        start = time.perf_counter()
        verify(cnf, nvars, model)
        timings.append(time.perf_counter() - start)
    return {"witness_verified": checked["valid"], "verifier_literal_checks": checked["literal_checks"],
            "verifier_seconds": statistics.median(timings), "verifier_repeats": 7}


def build_instances(sizes: list[int], repeats: int, seed: int,
                    ratio: float, max_holes: int) -> list[dict]:
    instances = []
    for nvars in sizes:
        nclauses = round(ratio * nvars)
        for repeat in range(repeats):
            this_seed = seed + 1009 * nvars + repeat
            instances.append({"instance_id": f"random3sat_n{nvars:03d}_r{repeat:02d}",
                              "family": "random_3sat", "nvars": nvars, "seed": this_seed,
                              "expected_status": "UNKNOWN", "repeat": repeat,
                              "cnf": random_3sat(nvars, nclauses, this_seed)})
        this_seed = seed + 1_000_000 + nvars
        instances.append({"instance_id": f"easy_n{nvars:03d}", "family": "easy_forced_sat",
                          "nvars": nvars, "seed": this_seed, "expected_status": "SAT", "repeat": 0,
                          "cnf": easy_forced_sat(nvars, nclauses, this_seed)})
    for holes in range(2, max_holes + 1):
        cnf, nvars = pigeonhole_cnf(holes)
        instances.append({"instance_id": f"pigeonhole_h{holes:02d}", "family": "pigeonhole_cnf",
                          "nvars": nvars, "seed": None, "expected_status": "UNSAT", "repeat": 0,
                          "holes": holes, "cnf": cnf})
    instances.append({"instance_id": "greedy_trap", "family": "greedy_trap", "nvars": 3,
                      "seed": None, "expected_status": "SAT", "repeat": 0, "cnf": trap_cnf()})
    return instances


def run_benchmarks(args: argparse.Namespace) -> dict:
    output = Path(args.output)
    corpus = output / "corpus"
    corpus.mkdir(parents=True, exist_ok=True)
    all_instances = build_instances(args.sizes, args.repeats, args.seed, args.ratio, args.max_holes)
    rows = []
    instance_metadata = []
    methods = (("exact_dpll", solve_exact), ("backwards", solve_backwards), ("greedy_unit", solve_greedy_unit))
    start_all = time.perf_counter()
    for number, instance in enumerate(all_instances, 1):
        cnf = instance["cnf"]
        text = dimacs(cnf, instance["nvars"])
        encoded = text.encode("utf-8")
        filename = instance["instance_id"] + ".cnf"
        (corpus / filename).write_bytes(encoded)
        meta = {key: value for key, value in instance.items() if key != "cnf"}
        meta.update({"nclauses": len(cnf), "input_literals": sum(map(len, cnf)),
                     "input_bytes": len(encoded), "input_sha256": hashlib.sha256(encoded).hexdigest(),
                     "cnf_path": "corpus/" + filename})
        instance_metadata.append(meta)
        statuses = []
        for name, solver in methods:
            result = solver(cnf, instance["nvars"], max_literal_checks=args.work_limit, max_seconds=args.seconds)
            result.update(verification_measurements(cnf, instance["nvars"], result["model"]))
            row = {**meta, "method": name, **result}
            if row["status"] == "SAT" and row["witness_verified"] is not True:
                raise AssertionError(f"Invalid witness from {name} on {instance['instance_id']}")
            if row["status"] in ("SAT", "UNSAT") and meta["expected_status"] != "UNKNOWN" and row["status"] != meta["expected_status"]:
                raise AssertionError(f"Known construction disagrees: {name} on {instance['instance_id']}")
            rows.append(row)
            statuses.append(f"{name}={row['status']}({row['literal_checks']})")
        if not args.quiet:
            print(f"[{number}/{len(all_instances)}] {instance['instance_id']}: " + " ".join(statuses), flush=True)

    trap = trap_cnf()
    trial = [0, -1, 0, 0]
    local_consistent, _ = propagate(trap, trial, Budget())
    counterexample = {
        "cnf": trap, "description": "False-first, numerical-variable-order unit propagation without backtracking or pure literals.",
        "false_x_passes_unit_consistency": local_consistent,
        "false_x_exact_status": solve_exact(trap, 3, (-1,))["status"],
        "full_formula_exact_status": solve_exact(trap, 3)["status"],
        "greedy_status": solve_greedy_unit(trap, 3)["status"],
        "known_witness": [True, False, False],
        "known_witness_verified": verify(trap, 3, [True, False, False])["valid"],
    }
    summary = {}
    for name, _ in methods:
        selected = [row for row in rows if row["method"] == name]
        summary[name] = {status: sum(row["status"] == status for row in selected)
                         for status in ("SAT", "UNSAT", "UNKNOWN", "STUCK")}
        summary[name]["literal_checks_total"] = sum(row["literal_checks"] for row in selected)
    payload = {
        "schema_version": 1,
        "title": "SAT search, checking, and backwards construction experiment",
        "solver_version": SOLVER_VERSION,
        "source_sha256": hashlib.sha256(Path(__file__).read_bytes()).hexdigest(),
        "created_utc": datetime.now(timezone.utc).isoformat(),
        "environment": {"python": sys.version, "platform": platform.platform(), "implementation": platform.python_implementation()},
        "config": {key: value for key, value in vars(args).items() if key != "quiet"},
        "notes": [
            "Finite benchmarks do not establish P=NP or P!=NP, or asymptotic complexity of any solver.",
            "This deliberately simple DPLL is not a state-of-the-art SAT solver.",
            "literal_checks counts inspections of CNF/assumption literals. Other counters and wall time expose additional overhead; it is not a complete machine-step count.",
            "assignment_slots_copied counts logical assignment entries initialized/copied by explicit solver operations; it does not count every interpreter allocation or scan of an assignment array.",
            "Input size includes nvars, nclauses, literal occurrences, and serialized DIMACS bytes. Log-sized variable encodings matter for bit complexity.",
            "Duplicate clauses are allowed. Random 3-SAT chooses three distinct variables per clause, independent random signs, and round(ratio*n) clauses.",
            "Easy controls have one unit clause for every variable, then random planted-satisfied 3-clauses up to the same total clause count.",
            "Pigeonhole instances are general CNF, not exclusively 3-SAT; h+1 pigeons must occupy h holes without sharing.",
            "Backwards construction discards oracle witnesses, using only decisions. All queries share one work/time budget. Success uses n+1 queries; oracle time is not assumed constant.",
            "UNKNOWN is a resource limit, never UNSAT. A backwards UNKNOWN can have known_satisfiability=SAT when witness construction did not finish.",
            "STUCK is an incomplete greedy search, never a global UNSAT claim. Greedy uses false-first numerical variable order, unit propagation only, no pure-literal heuristic.",
            "All returned SAT witnesses are independently checked; no generic short UNSAT certificate is measured here.",
            "Verifier time is the median of seven calls. Work is more reproducible than wall time; tiny timings include interpreter/call overhead.",
            "Censored runs remain in results; their recorded work is a lower bound on work needed by that run to finish.",
        ],
        "instances": instance_metadata,
        "records": rows,
        "counterexample": counterexample,
        "summary": summary,
        "total_elapsed_seconds": time.perf_counter() - start_all,
    }
    output.mkdir(parents=True, exist_ok=True)
    (output / "results.json").write_text(json.dumps(payload, indent=2) + "\n", encoding="utf-8")
    fieldnames = sorted({key for row in rows for key in row if key != "model"})
    with (output / "results.csv").open("w", newline="", encoding="utf-8") as handle:
        writer = csv.DictWriter(handle, fieldnames=fieldnames)
        writer.writeheader()
        writer.writerows({key: value for key, value in row.items() if key != "model"} for row in rows)
    print(json.dumps({"instances": len(all_instances), "runs": len(rows), "summary": summary,
                      "elapsed_seconds": payload["total_elapsed_seconds"], "output": str(output)}, indent=2))
    return payload


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    modes = parser.add_mutually_exclusive_group()
    modes.add_argument("--quick", action="store_true", help="Small validation-scale benchmark")
    modes.add_argument("--standard", action="store_true", help="Default 64-instance benchmark")
    parser.add_argument("--output", default="results")
    parser.add_argument("--sizes", type=lambda value: [int(part) for part in value.split(",")], default=None)
    parser.add_argument("--repeats", type=int, default=None, help="Random instances per variable count")
    parser.add_argument("--seed", type=int, default=20261201)
    parser.add_argument("--ratio", type=float, default=4.26, help="Random clauses per variable; a stress setting, not an exact finite-size threshold")
    parser.add_argument("--max-holes", type=int, default=None)
    parser.add_argument("--work-limit", type=int, default=2_000_000, help="Literal inspections per method per instance; shared by all backward queries")
    parser.add_argument("--seconds", type=float, default=3.0, help="Backup wall-time cap per method per instance")
    parser.add_argument("--quiet", action="store_true")
    args = parser.parse_args()
    args.sizes = args.sizes or ([8, 12, 20, 32] if args.quick else [12, 20, 28, 40, 56, 72, 96, 128])
    args.repeats = args.repeats if args.repeats is not None else (2 if args.quick else 6)
    args.max_holes = args.max_holes if args.max_holes is not None else (4 if args.quick else 8)
    if min(args.sizes) < 3 or args.repeats < 1 or args.max_holes < 2 or args.work_limit < 0 or args.seconds < 0 or args.ratio < 1:
        parser.error("Require sizes>=3, repeats>=1, max-holes>=2, work-limit>=0, seconds>=0, ratio>=1")
    return args


if __name__ == "__main__":
    run_benchmarks(parse_args())
