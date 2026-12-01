"""Check one representative per terminal code class for a weighted excess."""
import argparse
from collections import Counter
from concurrent.futures import ProcessPoolExecutor
import json
from pathlib import Path
import time

from leave_compact import key
from weighted_solver import solve


def check(task):
    i, row, codim = task
    witness, result, first, cuts = solve(row, 5, False, codim)
    return {"index": i, "status": result, "initial": first, "cuts": cuts, "witness": witness}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("input", type=Path)
    parser.add_argument("output", type=Path)
    parser.add_argument("--workers", type=int, default=4)
    parser.add_argument("--codim", action="store_true")
    args = parser.parse_args()
    rows = {tuple(map(int, row.split())) for row in args.input.read_text().splitlines() if row.strip()}
    assert all(len(row) == 256 and sum(row) == 35 for row in rows)
    classes = {}
    for row in sorted(rows):
        classes.setdefault(key(row), row)
    tasks = [(i, row, args.codim) for i, row in enumerate(classes.values())]
    results = Counter()
    initial = Counter()
    start = time.monotonic()
    with args.output.open("w") as dest, ProcessPoolExecutor(max_workers=args.workers) as pool:
        for processed, result in enumerate(pool.map(check, tasks, chunksize=8), 1):
            dest.write(json.dumps(result) + "\n")
            results[result["status"]] += 1
            initial[result["initial"]] += 1
            if processed % 100 == 0 or result["witness"]:
                dest.flush()
                print(processed, "/", len(tasks), dict(results), int(time.monotonic() - start), flush=True)
    print("representatives", len(rows), "classes", len(classes), "initial", dict(initial),
          "status", dict(results), "seconds", round(time.monotonic() - start, 2), flush=True)
    if any(status != "INFEASIBLE" for status in results):
        raise SystemExit("terminal model has survivors or unresolved cases")


if __name__ == "__main__":
    main()
