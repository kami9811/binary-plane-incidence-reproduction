"""Independent exact plane-free leave feasibility for rank-eight code lifts."""
import argparse
from collections import Counter
from concurrent.futures import ProcessPoolExecutor
from itertools import combinations
from pathlib import Path
from ortools.sat.python import cp_model


def status(t):
    points = [p for p, s in enumerate(t) if s]
    point_set = set(points)
    assert len(t) == 256 and sum(t) == 35 and 0 not in point_set
    lines = [(p, q, p ^ q) for p, q in combinations(points, 2) if q < p ^ q and p ^ q in point_set]
    at = {p: [] for p in points}
    for i, line in enumerate(lines):
        for p in line:
            a, b = (q for q in line if q != p)
            bit = p.bit_length() - 1
            direction = a if not (a >> bit) & 1 else b
            at[p].append((i, direction))
    if any(len(at[p]) < 3 * t[p] for p in points):
        return "DEGREE"
    model = cp_model.CpModel()
    take = [model.new_bool_var(f"L{i}") for i in range(len(lines))]
    for p in points:
        model.add(sum(take[i] for i, _ in at[p]) == 3 * t[p])
        for k in range(8):
            directions = [take[i] for i, d in at[p] if (d >> k) & 1]
            if directions:
                model.add(sum(directions) == 2 * model.new_int_var(0, len(directions) // 2, "half"))
    line_masks = [(sum(1 << p for p in line), take[i]) for i, line in enumerate(lines)]
    planes = set()
    for a, b, c in combinations(points, 3):
        plane = {a, b, c, a ^ b, a ^ c, b ^ c, a ^ b ^ c}
        if len(plane) == 7 and plane <= point_set:
            planes.add(sum(1 << p for p in plane))
    for plane in planes:
        choices = [var for line, var in line_masks if line & plane == line]
        assert len(choices) == 7
        model.add(sum(choices) <= 6)
    solver = cp_model.CpSolver()
    solver.parameters.num_workers = 1
    return solver.status_name(solver.solve(model))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("input", type=Path)
    parser.add_argument("--workers", type=int, default=4)
    args = parser.parse_args()
    with args.input.open() as source:
        data = {tuple(map(int, line.split())) for line in source if line.strip()}
    counts = Counter()
    with ProcessPoolExecutor(max_workers=args.workers) as pool:
        for row, answer in zip(sorted(data), pool.map(status, sorted(data), chunksize=12)):
            counts[answer] += 1
            if answer not in {"DEGREE", "INFEASIBLE"}:
                print(answer, row, flush=True)
    print("unique", len(data), dict(counts), flush=True)
    assert all(answer in {"DEGREE", "INFEASIBLE"} for answer in counts)


if __name__ == "__main__":
    main()
