"""Compare two generated lists exactly up to linear coordinates, rank by rank."""
import argparse
import json
from pathlib import Path
from leave_compact import key


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("first", type=Path)
    parser.add_argument("second", type=Path)
    args = parser.parse_args()
    first = json.loads(args.first.read_text())
    second = json.loads(args.second.read_text())
    assert set(first) == set(second)
    for rank in sorted(first, key=int):
        left = {key(row) for row in first[rank]}
        right = {key(row) for row in second[rank]}
        assert len(left) == len(first[rank]) and len(right) == len(second[rank])
        if left != right:
            raise ValueError(f"rank {rank}: symmetric difference of size {len(left ^ right)}")
        print(f"rank {rank}: {len(left)} classes; symmetric difference 0", flush=True)


if __name__ == "__main__":
    main()
