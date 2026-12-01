"""Regenerate the deficiency-five point types and compare with the archive."""

import argparse
import hashlib
import json
from pathlib import Path
import subprocess
import tempfile
import time

HERE = Path(__file__).resolve().parent
ARCHIVE = HERE.parents[1] / "weighted" / "data" / "delta5-rank7.json"
NAUTY_UNITS = ("nauty", "nausparse", "naugraph", "nautil", "schreier", "naurng")
EXPECTED_TYPES = (0, 0, 1, 14, 477, 9998, 36000)
EXPECTED_HEAVY = 27915


def build(args, scratch):
    nauty = args.nauty.resolve()
    if not (nauty / "nauty.h").is_file():
        raise ValueError("Configure the nauty source directory with --enable-tls first.")
    objects = []
    for unit in NAUTY_UNITS:
        obj = scratch / f"{unit}.o"
        subprocess.run(
            [args.cc, "-O3", "-std=gnu11", "-DUSE_TLS", "-I", str(nauty), "-c",
             str(nauty / f"{unit}.c"), "-o", str(obj)],
            check=True,
        )
        objects.append(str(obj))
    executable = scratch / "point_types"
    subprocess.run(
        [args.cxx, "-O3", "-std=c++17", "-Wall", "-Wextra", "-DUSE_TLS",
         "-I", str(nauty), str(HERE / "point_types.cpp"), *objects, "-o", str(executable)],
        check=True,
    )
    return executable


def compare(executable, scratch):
    raw = ARCHIVE.read_bytes()
    archive = json.loads(raw)
    print("archive_sha256", hashlib.sha256(raw).hexdigest(), flush=True)
    if set(archive) != set(map(str, range(1, 8))):
        raise ValueError("Expected an archive containing ranks one through seven.")
    totals = {"generated": 0, "heavy": 0}
    fresh = {}
    for rank, expected in enumerate(EXPECTED_TYPES, start=1):
        rows = archive[str(rank)]
        if any(len(row) != 1 << rank for row in rows):
            raise ValueError(f"Wrong archive row length at rank {rank}.")
        text = scratch / f"archive-{rank}.txt"
        with text.open("w", encoding="ascii") as file:
            for row in rows:
                file.write(" ".join(map(str, row)) + "\n")
        report = subprocess.check_output(
            [str(executable), "compare", str(scratch), str(rank), str(text)], text=True,
        ).strip()
        print(report, flush=True)
        fields = dict(entry.split("=") for entry in report.split(": ", 1)[1].split())
        if int(fields["generated"]) != expected:
            raise ValueError(f"Unexpected terminal type count at rank {rank}.")
        with (scratch / f"types-{rank}.txt").open(encoding="ascii") as stream:
            fresh[str(rank)] = [list(map(int, line.split())) for line in stream]
        if len(fresh[str(rank)]) != expected or any(len(row) != 1 << rank for row in fresh[str(rank)]):
            raise ValueError(f"Incomplete generated coordinates at rank {rank}.")
        for field in totals:
            totals[field] += int(fields[field])
    if totals["generated"] != sum(EXPECTED_TYPES) or totals["heavy"] != EXPECTED_HEAVY:
        raise ValueError(f"Unexpected totals: {totals}")
    (scratch / "candidates.json").write_text(json.dumps(fresh, separators=(",", ":")) + "\n")
    print(f"Terminal solver input: {scratch / 'candidates.json'}", flush=True)
    print(f"PASS terminal_types={totals['generated']} heavy={totals['heavy']}", flush=True)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--nauty", type=Path, required=True, help="configured nauty source directory")
    parser.add_argument("--directory", type=Path, help="new directory for replay outputs")
    parser.add_argument("--workers", type=int, default=3)
    parser.add_argument("--cc", default="cc")
    parser.add_argument("--cxx", default="c++")
    args = parser.parse_args()
    if args.workers < 1:
        parser.error("--workers must be positive")
    if args.directory:
        scratch = args.directory.resolve()
        scratch.mkdir(parents=True)
    else:
        scratch = Path(tempfile.mkdtemp(prefix="point-types-"))
    print(f"scratch {scratch}", flush=True)
    started = time.monotonic()
    executable = build(args, scratch)
    subprocess.run([str(executable), "generate", str(scratch), str(args.workers), "1", "7"], check=True)
    generation_finished = time.monotonic()
    compare(executable, scratch)
    print(f"build_and_generation_seconds={generation_finished-started:.3f} "
          f"end_to_end_seconds={time.monotonic()-started:.3f}", flush=True)


if __name__ == "__main__":
    main()
