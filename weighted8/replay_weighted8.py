"""Regenerate the marked repeated-line rank-eight classification."""
import argparse
import json
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile


SOURCE = Path(__file__).resolve().parent
EXPECTED_PREFIXES = {"relaxed": (23540, 43909), "fiber": (525, 145), "strong": (147, 28)}
FILES = (
    "leave_batch.cpp", "leave_children_gauge.cpp", "weighted_saturation.inc",
    "leave_frontier.py", "leave_compact.py", "first_lift.py", "check_last_weighted.cpp",
    "weighted_solver.py", "terminal.py", "terminal_linear.py", "last_lift.py",
)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--variant", choices=["relaxed", "fiber", "strong"], default="relaxed")
    parser.add_argument("--directory", type=Path)
    parser.add_argument("--compiler", default="c++")
    parser.add_argument("--workers", type=int, default=4)
    parser.add_argument("--codim", action="store_true")
    parser.add_argument("--linear", action="store_true")
    args = parser.parse_args()
    if args.directory:
        target = args.directory.resolve()
        target.mkdir(parents=True)
    else:
        target = Path(tempfile.mkdtemp(prefix="rank8-weighted-"))
    print("Artifacts in", target, flush=True)
    for name in FILES:
        shutil.copyfile(SOURCE / name, target / name)

    def run(*cmd, **io):
        print("+", *cmd, flush=True)
        subprocess.run(cmd, cwd=target, check=True, **io)

    flags = ["-DPROJECTED_MAXIMAL"] if args.variant == "strong" else ["-DNO_PENCIL_LIFTS"]
    if args.variant == "relaxed":
        flags.append("-DNO_WEIGHTED_SATURATION")
    compiler = (args.compiler, "-O3", "-std=c++17")
    run(*compiler, *flags, "-DWEIGHTED_PREFIX", "leave_batch.cpp", "-o", "leave_batch_prefix")
    run(*compiler, *flags, "-DWEIGHTED_FIRST_LIFT", "-DALL_PARENTS",
        "leave_batch.cpp", "-o", "leave_batch_weighted_first")
    run(sys.executable, "leave_frontier.py", "5", "replay", "--dim", "6",
        "--binary", "leave_batch_prefix", "--workers", str(args.workers))
    run(sys.executable, "first_lift.py", "leave5_replay/rank6.json", "rank7.json",
        "--workers", str(args.workers))
    flags = [] if args.variant == "strong" else ["-DNO_STRONG_FINAL"]
    if args.variant == "relaxed":
        flags.append("-DNO_FINAL_DEGREE")
    run(*compiler, *flags, "check_last_weighted.cpp", "-o", "check_last_weighted")
    run(sys.executable, "last_lift.py", "rank7.json", "rank8.txt", "--workers", str(args.workers))
    observed = (
        len(json.loads((target / "leave5_replay/rank6.json").read_text())),
        len(json.loads((target / "rank7.json").read_text())),
        len((target / "rank8.txt").read_text().splitlines()),
    )
    if observed[:2] != EXPECTED_PREFIXES[args.variant] or (args.variant == "strong" and observed[2]):
        raise RuntimeError(f"unexpected prefix counts or strong terminal rows: {observed}")
    print("rank-six classes, rank-seven classes, and coordinate lifts:", observed, flush=True)
    if args.variant != "strong":
        run(sys.executable, SOURCE.parent / "audit/rank8/terminal_domains.py", "weighted",
            SOURCE / "rank8-three-certificate.txt", target / "rank8.txt")
    extra = ["--codim"] if args.codim else []
    run(sys.executable, "terminal.py", "rank8.txt", "terminal.jsonl",
        "--workers", str(args.workers), *extra)
    if args.linear:
        run(sys.executable, "terminal_linear.py", "rank8.txt")


if __name__ == "__main__":
    main()
