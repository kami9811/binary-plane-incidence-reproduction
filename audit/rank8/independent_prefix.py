"""Generate rank-eight ancestors with the independent point-types engine."""
import argparse
import json
from pathlib import Path
import shutil
import subprocess
import tempfile


HERE = Path(__file__).resolve().parent
SOURCE = HERE.parent / "types" / "point_types.cpp"
EXPECTED = {
    "ordinary": (4, 19, 132, 1275, 12862, 23100, 1670),
    "marked": (5, 27, 193, 1519, 9360, 23540, 43909),
}
NAUTY_UNITS = ("nauty", "nausparse", "naugraph", "nautil", "schreier", "naurng")


def build(args, scratch):
    source = scratch / SOURCE.name
    shutil.copyfile(SOURCE, source)
    with (HERE / "independent_prefix.patch").open() as patch:
        subprocess.run(["patch", "-s", "-f", source], stdin=patch, check=True)
    nauty = args.nauty.resolve()
    objects = []
    for unit in NAUTY_UNITS:
        obj = scratch / (unit + ".o")
        subprocess.run([args.cc, "-O3", "-std=gnu11", "-DUSE_TLS", "-I", nauty, "-c",
                        nauty / (unit + ".c"), "-o", obj], check=True)
        objects.append(obj)
    executable = scratch / "prefix"
    subprocess.run([args.cxx, "-O3", "-std=c++17", "-Wall", "-Wextra", "-DUSE_TLS",
                    "-pthread", "-I", nauty, source, *objects, "-o", executable], check=True)
    return executable


def compare(binary, branch, independent, reference):
    for rank, expected in enumerate(EXPECTED[branch], 1):
        path = reference / "leave5_audit" / f"rank{rank}.json"
        if branch == "marked" and rank == 7:
            path = reference / "rank7.json"
        rows = json.loads(path.read_text())
        if len(rows) != expected or any(len(row) != 1 << rank for row in rows):
            raise ValueError(f"unexpected dimensions or count in {path}")
        reference_text = independent / f"reference-{rank}.txt"
        with reference_text.open("w") as file:
            for row in rows:
                print(*row, file=file)
        subprocess.run([binary, "compare", independent, str(rank), reference_text], check=True)


def write_parents(independent, branch):
    """Record literal zero-based row indices of parents in the independent levels."""
    parents = {(35,): 0}
    table = independent / "parents.tsv"
    with table.open("w") as out:
        print("rank", "child_index", "parent_index", sep="\t", file=out)
        for rank in range(1, 8):
            children = {}
            half = 1 << (rank - 1)
            source = independent / f"level-{rank}.txt"
            with source.open() as file:
                for index, line in enumerate(file):
                    row = tuple(map(int, line.split()))
                    parent = tuple(a + b for a, b in zip(row[:half], row[half:]))
                    if len(row) != 2 * half or parent not in parents or row in children:
                        raise ValueError(f"invalid parent link at rank {rank}, row {index}")
                    if branch == "marked" and rank == 7:
                        if not 2 <= row[0] <= 5 or not 4 <= row[half] <= 10 or max(row) > 10:
                            raise ValueError(f"invalid marked lift in row {index}")
                    children[row] = index
                    print(rank, index, parents[parent], sep="\t", file=out)
            parents = children
    print("Parent links", table, flush=True)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("nauty", type=Path, help="configured nauty source with TLS enabled")
    parser.add_argument("--ordinary-reference", type=Path, help="nauty_replay.py simple-fast scratch")
    parser.add_argument("--marked-reference", type=Path, help="nauty_replay.py weighted-relaxed scratch")
    parser.add_argument("--workers", type=int, default=2)
    parser.add_argument("--cc", default="cc")
    parser.add_argument("--cxx", default="c++")
    args = parser.parse_args()
    references = {"ordinary": args.ordinary_reference, "marked": args.marked_reference}
    if not any(references.values()) or args.workers < 1:
        parser.error("supply a reference scratch directory and a positive worker count")
    scratch = Path(tempfile.mkdtemp(prefix="rank8-independent-prefix-"))
    print("Scratch", scratch, flush=True)
    binary = build(args, scratch)
    for branch, reference in references.items():
        if reference is None:
            continue
        print("Independent branch", branch, flush=True)
        independent = scratch / branch
        independent.mkdir()
        subprocess.run([binary, "generate", independent, str(args.workers), "1", "7", branch],
                       check=True)
        write_parents(independent, branch)
        compare(binary, branch, independent, reference.resolve())


if __name__ == "__main__":
    main()
