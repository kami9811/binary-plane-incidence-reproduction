"""Run the released prefix/lift pipeline with a different isomorphism backend."""
import argparse
import os
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile


HERE = Path(__file__).resolve().parent
RELEASE = HERE.parents[1]


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("nauty", type=Path, help="Configured source tree for nauty 2.9")
    parser.add_argument("variant", choices=("simple-fast", "simple-maximum", "simple-all",
                                            "weighted-relaxed", "weighted-fiber", "weighted-strong"))
    parser.add_argument("--workers", type=int, default=2)
    parser.add_argument("--cc", default="cc")
    parser.add_argument("--cxx", default="c++")
    parser.add_argument("--scratch-parent", type=Path)
    args = parser.parse_args()
    scratch = Path(tempfile.mkdtemp(prefix=args.variant + "-", dir=args.scratch_parent))
    print("Scratch", scratch, flush=True)
    nauty = args.nauty.resolve()
    library = scratch / "canonical.so"
    subprocess.run([
        args.cc, "-O3", "-shared", "-fPIC", "-I", str(nauty),
        str(HERE / "canonical.c"), *(str(nauty / f"{name}.c") for name in (
            "nauty", "nautil", "naugraph", "schreier", "naurng")), "-o", str(library),
    ], check=True)
    branch, variant = args.variant.split("-", 1)
    source = RELEASE / ("rank8" if branch == "simple" else "weighted8")
    selected = source / {"maximum": "max-only", "all": "all-positive"}.get(variant, ".")
    files = ("leave_batch.cpp", "leave_children_gauge.cpp", "leave_frontier.py")
    if branch == "weighted":
        files += ("first_lift.py", "last_lift.py", "weighted_saturation.inc")
    for name in files:
        shutil.copyfile(selected / name, scratch / name)
    shutil.copyfile(HERE / "leave_compact.py", scratch / "leave_compact.py")
    env = {**os.environ, "RANK8_NAUTY_LIBRARY": str(library), "PYTHONDONTWRITEBYTECODE": "1"}

    def run(*command, **kwargs):
        print("+", *command, flush=True)
        subprocess.run(command, cwd=scratch, env=env, check=True, **kwargs)

    compiler = (args.cxx, "-O3", "-std=c++17")
    workers = str(args.workers)
    python = sys.executable
    if branch == "simple":
        flags = ("-DALL_PARENTS",) if variant == "all" else ()
        run(*compiler, "-DSATURATING8", "-DNO_PENCIL_LIFTS", *flags,
            "leave_batch.cpp", "-o", "leave_batch_sat8")
        run(python, "leave_frontier.py", "5", "audit", "--dim", "7", "--saturation",
            "--workers", workers)
        run(*compiler, source / "check_last.cpp", "-o", "check_last")
        import json
        with (scratch / "rank7.txt").open("w") as out:
            for row in json.loads((scratch / "leave5_audit/rank7.json").read_text()):
                print(*row, file=out)
        with (scratch / "rank7.txt").open() as source, (scratch / "rank8.txt").open("w") as out:
            run("./check_last", stdin=source, stdout=out)
    else:
        flags = ["-DPROJECTED_MAXIMAL"] if variant == "strong" else ["-DNO_PENCIL_LIFTS"]
        if variant == "relaxed":
            flags.append("-DNO_WEIGHTED_SATURATION")
        shutil.copyfile(source / "check_last_weighted.cpp", scratch / "check_last_weighted.cpp")
        run(*compiler, *flags, "-DWEIGHTED_PREFIX", "leave_batch.cpp", "-o", "leave_batch_prefix")
        run(*compiler, *flags, "-DWEIGHTED_FIRST_LIFT", "-DALL_PARENTS",
            "leave_batch.cpp", "-o", "leave_batch_weighted_first")
        run(python, "leave_frontier.py", "5", "audit", "--dim", "6",
            "--binary", "leave_batch_prefix", "--workers", workers)
        run(python, "first_lift.py", "leave5_audit/rank6.json", "rank7.json",
            "--workers", workers)
        final_flags = [] if variant == "strong" else ["-DNO_STRONG_FINAL"]
        if variant == "relaxed":
            final_flags.append("-DNO_FINAL_DEGREE")
        run(*compiler, *final_flags, "check_last_weighted.cpp", "-o", "check_last_weighted")
        run(python, "last_lift.py", "rank7.json", "rank8.txt", "--workers", workers)

    terminal = scratch / "rank8.txt"
    if args.variant == "weighted-strong":
        if terminal.read_text().strip():
            raise ValueError("The strong weighted traversal must have no terminal rows.")
    else:
        reference = (RELEASE / "rank8/weak-rank8-six.txt" if branch == "simple"
                     else RELEASE / "weighted8/rank8-three-certificate.txt")
        run(python, HERE / "terminal_domains.py", branch, reference, terminal)


if __name__ == "__main__":
    main()
