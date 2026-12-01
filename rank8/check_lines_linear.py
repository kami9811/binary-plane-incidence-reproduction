"""Test exact rank-eight line selections by binary elimination and enumeration."""
import argparse
from collections import Counter
from itertools import combinations
from pathlib import Path


def evaluate(t):
    support = {p for p, s in enumerate(t) if s}
    assert len(t) == 256 and sum(t) == 35 and 0 not in support
    lines = [(a, b, a ^ b) for a, b in combinations(sorted(support), 2)
             if b < a ^ b and a ^ b in support]
    length = len(lines)
    equations = {}
    incidence = {}
    for p in support:
        degree = 0
        pencil = [0] * 8
        for i, line in enumerate(lines):
            if p not in line:
                continue
            bit = 1 << i
            degree |= bit
            direction = min(q for q in line if q != p)
            for j, _ in enumerate(pencil):
                if direction >> j & 1:
                    pencil[j] |= bit
        if degree.bit_count() < 3 * t[p]:
            return "degree", 0
        incidence[p] = degree
        for mask, rhs in [(degree, t[p] % 2), *((row, 0) for row in pencil)]:
            while mask:
                pivot = mask.bit_length() - 1
                if pivot not in equations:
                    equations[pivot] = (mask, rhs)
                    break
                row, value = equations[pivot]
                mask ^= row
                rhs ^= value
            if not mask and rhs:
                return "inconsistent parity", 0

    def solve_with_free_bits(free, homogeneous):
        value = free
        for k, (row, rhs) in sorted(equations.items()):
            target = 0 if homogeneous else rhs
            if (row & value).bit_count() % 2 != target:
                value |= 1 << k
        return value

    bases = [solve_with_free_bits(1 << k, True) for k in range(length) if k not in equations]
    particular = solve_with_free_bits(0, False)
    assert all((row & particular).bit_count() % 2 == rhs for row, rhs in equations.values())
    assert all((row & basis).bit_count() % 2 == 0 for basis in bases for row, _ in equations.values())
    planes = {frozenset((a, b, c, a ^ b, a ^ c, b ^ c, a ^ b ^ c))
              for a, b, c in combinations(support, 3) if c != a ^ b}
    plane_masks = [sum(1 << k for k, line in enumerate(lines) if set(line) <= plane)
                   for plane in planes if plane <= support]
    assert all(mask.bit_count() == 7 for mask in plane_masks)
    degree_solutions = 0
    for i in range(1 << len(bases)):
        if i:
            particular ^= bases[(i & -i).bit_length() - 1]
        if all((mask & particular).bit_count() == 3 * t[p] for p, mask in incidence.items()):
            degree_solutions += 1
            if all(mask & particular != mask for mask in plane_masks):
                return "feasible", len(bases)
    reason = "all solutions contain a plane" if degree_solutions else "no exact degrees"
    return reason, len(bases)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("input", type=Path)
    args = parser.parse_args()
    with args.input.open() as source:
        data = {tuple(map(int, line.split())) for line in source if line.strip()}
    summary = Counter()
    max_nullity = 0
    for t in sorted(data):
        status, nullity = evaluate(t)
        summary[status] += 1
        max_nullity = max(max_nullity, nullity)
        if status == "feasible":
            print(status, t)
    print("unique", len(data), dict(summary), "max nullity", max_nullity)
    assert not summary["feasible"]


if __name__ == "__main__":
    main()
