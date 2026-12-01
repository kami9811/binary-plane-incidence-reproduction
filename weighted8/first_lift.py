"""Lift all admissible rank-six quotients along one axis of the marked line."""
import argparse
import concurrent.futures
import json
from pathlib import Path
import time
from leave_frontier import children


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("prefix", type=Path)
    parser.add_argument("output", type=Path)
    parser.add_argument("--workers", type=int, default=4)
    parser.add_argument("--binary", default="leave_batch_weighted_first")
    args = parser.parse_args()
    rows = json.loads(args.prefix.read_text())
    items = list(enumerate(rows))
    binary = str(Path(__file__).resolve().parent / args.binary)
    jobs = [(7, binary, items[i:i+4]) for i in range(0, len(rows), 4)]
    result = {}
    start = time.monotonic()
    last = start
    with concurrent.futures.ProcessPoolExecutor(max_workers=args.workers) as pool:
        for i, batch in enumerate(pool.map(children, jobs), 1):
            result.update(batch)
            now = time.monotonic()
            if now - last > 30:
                print("batches", i, "/", len(jobs), "types", len(result), "elapsed", round(now-start), flush=True)
                last = now
    args.output.write_text(json.dumps(sorted(result.values()), separators=(",", ":")))
    print("parents", len(rows), "children", len(result), "elapsed", round(time.monotonic()-start))


if __name__ == "__main__":
    main()
