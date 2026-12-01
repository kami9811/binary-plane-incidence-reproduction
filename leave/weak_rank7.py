"""Regenerate the weakly filtered deficiency-five types through rank seven."""
from argparse import ArgumentParser
import json
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile

HERE = Path(__file__).resolve().parent


def main():
    parser = ArgumentParser(description=__doc__)
    parser.add_argument("--directory", type=Path)
    parser.add_argument("--workers", type=int, default=3)
    parser.add_argument("--compiler", default="c++")
    args = parser.parse_args()
    scratch = args.directory or Path(tempfile.mkdtemp(prefix="weak-prefix-"))
    scratch = scratch.resolve()
    scratch.mkdir(exist_ok=True, parents=True)
    for source in ("leave_batch.cpp", "leave_children_gauge.cpp", "leave_frontier.py", "leave_compact.py"):
        if HERE != scratch:
            shutil.copyfile(HERE / source, scratch / source)
    for binary, flags in (("leave_batch_simple", []), ("leave_batch_simple_final", ["-DFINAL_SPACE"])):
        subprocess.run([args.compiler, "-O3", "-std=c++17", *flags, "leave_batch.cpp",
                        "-o", binary], check=True, cwd=scratch)
    subprocess.run([sys.executable, "leave_frontier.py", "5", "weak", "--dim", "7",
                    "--final-only", "--workers", str(args.workers)], check=True, cwd=scratch)
    outfile = scratch / "leave5_weak" / "candidates.json"
    data = json.loads(outfile.read_text())
    counts = [len(data[str(rank)]) for rank in range(3, 8)]
    if counts != [1, 14, 477, 9998, 36000]:
        raise RuntimeError(f"Unexpected rank-three through rank-seven counts {counts}")
    print("PASS", counts, sum(counts), "types at", outfile, flush=True)


if __name__ == "__main__":
    main()
