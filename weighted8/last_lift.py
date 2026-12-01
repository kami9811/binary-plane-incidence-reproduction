"""Run independent marked terminal lifts in parallel and report aggregate counts."""
import argparse
from concurrent.futures import ProcessPoolExecutor
import json
from pathlib import Path
import re
import subprocess
import time


def worker(task):
    binary, rows = task
    text = "".join(" ".join(map(str, row)) + "\n" for row in rows)
    result = subprocess.run([binary], input=text, capture_output=True, text=True, check=True)
    match = re.fullmatch(r"parents (\d+) eligible (\d+) code lifts (\d+) "
                         r"saturation-and-degree bound (\d+) plus projected tests (\d+)\s*",
                         result.stderr)
    if not match:
        raise RuntimeError(f"unrecognized extension report {result.stderr!r}")
    return result.stdout, tuple(map(int, match.groups()))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("prefix", type=Path)
    parser.add_argument("output", type=Path)
    parser.add_argument("--binary", type=Path, default=Path("check_last_weighted"))
    parser.add_argument("--workers", type=int, default=4)
    args = parser.parse_args()
    binary = str(args.binary.resolve())
    rows = json.loads(args.prefix.read_text())
    batch_size = 128
    tasks = [(binary, rows[i:i+batch_size]) for i in range(0, len(rows), batch_size)]
    totals = [0] * 5
    start = time.monotonic()
    last = start
    with args.output.open("w") as dest, ProcessPoolExecutor(max_workers=args.workers) as pool:
        for i, (stdout, counts) in enumerate(pool.map(worker, tasks), 1):
            dest.write(stdout)
            for j, value in enumerate(counts):
                totals[j] += value
            now = time.monotonic()
            if now - last > 30:
                print(f"batches {i}/{len(tasks)} elapsed {int(now-start)} counts {totals}", flush=True)
                last = now
    print("parents", totals[0], "eligible", totals[1], "marked code lifts", totals[2],
          "post-saturation", totals[3], "after final projected filters", totals[4],
          "elapsed", round(time.monotonic() - start), flush=True)


if __name__ == "__main__":
    main()
