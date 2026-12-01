"""Classify normalized eight-graph deletion sets for seven two-coset partitions."""

from collections import Counter
from functools import reduce
from itertools import combinations
from operator import xor


def multiply(a, b):
    out = 0
    while b:
        if b & 1:
            out ^= a
        a <<= 1
        if a & 16:
            a ^= 0b10011
        b >>= 1
    return out


def evaluate(code, point):
    return multiply(code >> 4, point) ^ multiply(code & 15, multiply(point, point))


def mask(codes):
    return sum(1 << code for code in codes)


def point_plane(values):
    counts = Counter(values)
    return len(counts) == 4 and all(n == 2 for n in counts.values()) and reduce(xor, counts, 0) == 0


def maps_of(bits):
    while bits:
        low = bits & -bits
        yield low.bit_length() - 1
        bits ^= low


def main():
    quotient_lines = [(a, b, a ^ b) for a, b in combinations(range(1, 8), 2) if b < a ^ b]
    assert len(quotient_lines) == 7
    partitions = []
    for line in quotient_lines:
        kernels = [tuple(code for code in range(256)
                         if all(evaluate(code, p) in (0, r) for p in line))
                   for r in range(1, 16)]
        assert all(len(group) == 4 and 0 in group for group in kernels)
        assert all(a ^ b in group for group in kernels for a, b in combinations(group, 2))
        translated = [{mask(code ^ offset for code in group) for offset in range(256)}
                      for group in kernels]
        assert all(len(cosets) == 64 for cosets in translated)
        all_cosets = set().union(*translated)
        assert len(all_cosets) == 15 * 64
        partitions.append((tuple(map(mask, kernels)), all_cosets))

    origin, second = partitions[0]
    seeds = [(a, b) for a in origin for b in second if not (a & b)]
    survivors = {a | b for a, b in seeds}
    print("seed line", quotient_lines[0], "disjoint pairs", len(seeds), "distinct sets", len(survivors))
    for line, (kernels, cosets) in zip(quotient_lines[1:], partitions[1:]):
        survivors = {r for r in survivors
                     if any(r & a == a and r ^ a in cosets for a in kernels)}
        print("through line", line, "distinct sets", len(survivors))

    flat_survivors = {r for r in survivors if all(point_plane(evaluate(code, p) for code in maps_of(r))
                                                for p in range(1, 8))}
    known = {mask((multiply(a, multiply(u, u)) << 4) | multiply(a, u) for u in range(8))
             for a in range(1, 16)}
    print("all-line survivors", len(survivors), "point-flat survivors", len(flat_survivors),
          "known", len(known), "all-line symmetric difference", len(survivors ^ known),
          "point-flat symmetric difference", len(flat_survivors ^ known))
    assert len(known) == 15 and survivors == flat_survivors == known

    directions = {}
    for a in range(1, 16):
        subcode = [(multiply(a, multiply(u, u)) << 4) | multiply(a, u) for u in range(8)]
        directions[a] = tuple(frozenset(evaluate(code, p) for code in subcode) - {0}
                              for p in range(1, 8))
        assert all(len(line) == 3 for line in directions[a])
    compatible = set()
    for a, b in combinations(directions, 2):
        if all(x == y or x.isdisjoint(y) for x, y in zip(directions[a], directions[b])):
            compatible.add((a, b))
    units = [r for r in range(1, 16) if multiply(multiply(r, r), r) == 1]
    classes = {frozenset(multiply(a, r) for r in units) for a in directions}
    expected = {tuple(sorted(pair)) for coset in classes for pair in combinations(coset, 2)}
    assert len(classes) == 5 and len(compatible) == 15 and compatible == expected
    for coset in classes:
        common = set.intersection(*(set(directions[a]) for a in coset))
        assert len(common) == 1
    print("Row-compatible scale pairs:", len(compatible), "in five triples, each with one common line.")


if __name__ == "__main__":
    main()
