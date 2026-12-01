"""Rebuild rank-eight audit from the empty row space in a new directory."""
import argparse
import json
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile


HERE = Path(__file__).resolve().parent
VARIANTS = {"fast": HERE, "maximum": HERE / "max-only", "all": HERE / "all-positive"}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--variant", choices=VARIANTS, default="maximum")
    parser.add_argument("--directory", type=Path)
    parser.add_argument("--workers", type=int, default=3)
    parser.add_argument("--compiler", default="c++")
    parser.add_argument("--cp-sat", action="store_true")
    args = parser.parse_args()
    if args.directory:
        scratch = args.directory.resolve()
        scratch.mkdir(parents=True)
    else:
        scratch = Path(tempfile.mkdtemp(prefix="rank8-leave-audit-"))
    print("Artifacts in", scratch, flush=True)
    src = VARIANTS[args.variant]
    for name in ("leave_batch.cpp", "leave_children_gauge.cpp", "leave_frontier.py", "leave_compact.py"):
        shutil.copyfile(src / name, scratch / name)
    for name in ("check_last.cpp", "check_lines_linear.py", "check_lines.py"):
        shutil.copyfile(HERE / name, scratch / name)

    def run(*cmd, **io):
        print("+", *cmd, flush=True)
        subprocess.run(cmd, cwd=scratch, check=True, **io)

    extra = ["-DALL_PARENTS"] if args.variant == "all" else []
    run(args.compiler, "-O3", "-std=c++17", "-DSATURATING8", "-DNO_PENCIL_LIFTS", *extra,
        "leave_batch.cpp", "-o", "leave_batch_sat8")
    run(sys.executable, "leave_frontier.py", "5", "audit", "--dim", "7", "--saturation",
        "--workers", str(args.workers))
    prefix = scratch / "leave5_audit"
    counts = [len(json.loads((prefix / f"rank{i}.json").read_text())) for i in range(1, 8)]
    expected = [4, 19, 132, 1275, 12862, 23100, 1670]
    if counts != expected:
        raise RuntimeError(f"unexpected rank-one through rank-seven class counts {counts}")

    run(args.compiler, "-O3", "-std=c++17", "check_last.cpp", "-o", "check_last")
    rank7 = scratch / "rank7.txt"
    rank8 = scratch / "rank8.txt"
    with rank7.open("w") as dest:
        for row in json.loads((prefix / "rank7.json").read_text()):
            print(*row, file=dest)
    with rank7.open() as source, rank8.open("w") as dest:
        run("./check_last", stdin=source, stdout=dest)
    if not rank8.stat().st_size:
        raise RuntimeError("expected nonempty rank-eight audit input")
    run(sys.executable, HERE.parent / "audit/rank8/terminal_domains.py", "simple",
        HERE / "weak-rank8-six.txt", rank8)
    run(sys.executable, "check_lines_linear.py", rank8.name)
    if args.cp_sat:
        run(sys.executable, "check_lines.py", rank8.name, "--workers", str(args.workers))


if __name__ == "__main__":
    main()
