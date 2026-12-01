"""Compare regenerated JSON prefixes up to exact linear isomorphism."""
import argparse
import json
from pathlib import Path
import random
import time

from leave_compact import key


def random_row_action(row, rand):
    dimension = len(row).bit_length() - 1
    result = list(row)
    for _ in range(4 * dimension):
        a, b = rand.sample(range(dimension), 2)
        result = [result[p ^ ((p >> a & 1) << b)] for p in range(len(row))]
    return result


def load_classes(path):
    rows = json.loads(path.read_text())
    indexed = {key(row) for row in rows}
    if len(indexed) != len(rows):
        raise ValueError(f"duplicate isomorphism classes in {path}")
    return indexed


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("left", type=Path)
    parser.add_argument("right", type=Path)
    parser.add_argument("--subset", action="store_true", help="Only require that the left is contained in the right.")
    args = parser.parse_args()
    start = time.monotonic()
    left, right = load_classes(args.left), load_classes(args.right)
    print(len(left), len(right), "left-only", len(left - right), "right-only", len(right - left))
    if left - right or (not args.subset and right - left):
        raise ValueError("unexpected difference in linear-isomorphism classes")

    # Audit the implementation on shuffled coordinates using transvections.
    # The random seed is fixed and the samples supplement the exact set check.
    rand = random.Random(7028720)
    rows = json.loads(args.right.read_text())
    examples = rand.sample(rows, min(len(rows), 100))
    for row in examples:
        if len(row) >= 4 and key(row) != key(random_row_action(row, rand)):
            raise ValueError("canonical form changed under a transvection")
    print("canonical key invariance samples", len(examples),
          "elapsed seconds", round(time.monotonic() - start, 2))


if __name__ == "__main__":
    main()
