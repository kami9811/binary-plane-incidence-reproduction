"""Independent weighted terminal checker using affine parity and integer remainders."""
import argparse
from collections import Counter
from itertools import combinations
from pathlib import Path



def verify(t):
    points = [p for p, s in enumerate(t) if s]
    assert len(t) == 256 and sum(t) == 35 and 0 not in points
    support = set(points)
    lines = [(a, b, a ^ b) for a, b in combinations(points, 2) if b < a ^ b and a ^ b in support]
    heavy = [i for i, line in enumerate(lines) if all(t[p] > 1 for p in line)]
    assert heavy
    line_mask = [1 << i for i in range(len(lines))]
    at = {p: sum(line_mask[i] for i, line in enumerate(lines) if p in line) for p in points}
    equations = {}

    def consistent(mask, rhs):
        while mask:
            place = mask.bit_length() - 1
            if place not in equations:
                equations[place] = (mask, rhs)
                return True
            row, value = equations[place]
            mask ^= row
            rhs ^= value
        return not rhs

    for p in points:
        if not consistent(at[p], t[p] % 2):
            return "parity", 0
        direction = [(i, min(q for q in line if q != p)) for i, line in enumerate(lines) if p in line]
        for bit in range(8):
            mask = sum(line_mask[i] for i, q in direction if q >> bit & 1)
            if not consistent(mask, 0):
                return "parity", 0

    ordered = sorted(equations.items())
    def complete(free, homogeneous=False):
        for pivot, (row, rhs) in ordered:
            if (free & row).bit_count() % 2 != (0 if homogeneous else rhs):
                free |= 1 << pivot
        return free

    basis = [complete(line_mask[i], True) for i in range(len(lines)) if i not in equations]
    planes = set()
    for a, b, c in combinations(points, 3):
        full = {a, b, c, a ^ b, a ^ c, b ^ c, a ^ b ^ c}
        if len(full) == 7 and full <= support:
            planes.add(sum(line_mask[i] for i, line in enumerate(lines) if full.issuperset(line)))
    assert all(plane.bit_count() == 7 for plane in planes)
    remaining = [set() for _ in range(len(heavy) + 1)]
    for j in range(len(heavy)-1, -1, -1):
        remaining[j] = remaining[j+1] | set(lines[heavy[j]])

    def recurse(index, residual, present, repeated):
        if any(n and p not in remaining[index] for p, n in residual.items()):
            return False
        if any(present & plane == plane for plane in planes):
            return False
        if index == len(heavy):
            return repeated
        line_index = heavy[index]
        line = lines[line_index]
        cap = min(residual[p] for p in line)
        for count in range(cap + 1):
            later = residual.copy()
            for p in line:
                later[p] -= count
            if recurse(index + 1, later, present | (line_mask[line_index] if count else 0), repeated or bool(count)):
                return True
        return False

    odd = complete(0)
    for i in range(1 << len(basis)):
        if i:
            odd ^= basis[(i & -i).bit_length() - 1]
        residual = {p: (3 * t[p] - (at[p] & odd).bit_count()) // 2 for p in points}
        if min(residual.values()) >= 0 and recurse(0, residual, odd, False):
            return "feasible", len(basis)
    return "exact infeasible", len(basis)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("input", type=Path)
    parser.add_argument("--representatives", action="store_true", help="Input already lists a representative per class.")
    args = parser.parse_args()
    if not args.representatives:
        from leave_compact import key
    classes = {}
    for text in args.input.read_text().splitlines():
        if text.strip():
            row = tuple(map(int, text.split()))
            signature = row if args.representatives else key(row)
            classes.setdefault(signature, row)
    counts = Counter()
    maximum = 0
    for index, t in enumerate(classes.values()):
        status, nullity = verify(t)
        counts[status] += 1
        maximum = max(maximum, nullity)
        if status == "feasible":
            print("feasible", index, t)
    print("classes", len(classes), "results", dict(counts), "max nullity", maximum)
    if counts["feasible"]:
        raise SystemExit("found a plane-free weighted excess in the local model")


if __name__ == "__main__":
    main()
