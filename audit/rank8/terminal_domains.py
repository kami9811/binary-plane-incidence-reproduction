"""Exact rank-eight checks by finite local domains and explicit linear maps."""
import argparse
from collections import Counter, defaultdict
from dataclasses import dataclass
from itertools import combinations
from pathlib import Path
import time


SIZE = 256


@dataclass
class Geometry:
    points: tuple
    lines: tuple
    through: dict
    planes: tuple
    pairs: tuple


def read_tables(path):
    tables = [tuple(map(int, line.split())) for line in path.read_text().splitlines() if line.strip()]
    for table in tables:
        if len(table) != SIZE or sum(table) != 35 or table[0] or min(table) < 0 or max(table) > 5:
            raise ValueError(f"invalid rank-eight table in {path}")
    return tables


def form_weights(table):
    # Repeated butterfly transform of the signed evaluations of each form.
    transform = list(table)
    stride = 1
    while stride < SIZE:
        for start in range(0, SIZE, 2 * stride):
            for left in range(start, start + stride):
                a, b = transform[left], transform[left + stride]
                transform[left] = a + b
                transform[left + stride] = a - b
        stride *= 2
    return [(35 - value) // 2 for value in transform]


def geometry(table):
    points = tuple(p for p in range(1, SIZE) if table[p])
    support = set(points)
    pairs = [0] * SIZE
    line_set = set()
    for a, b in combinations(points, 2):
        c = a ^ b
        pairs[c] += 1
        if c in support:
            line_set.add(tuple(sorted((a, b, c))))
    lines = tuple(sorted(line_set))
    through = {p: set() for p in points}
    for i, line in enumerate(lines):
        for p in line:
            through[p].add(i)
    point_planes = set()
    for a, b, c in lines:
        line = {a, b, c}
        for p in support - line:
            coset = {p, p ^ a, p ^ b, p ^ c}
            if coset <= support:
                point_planes.add(frozenset(line | coset))
    planes = []
    for plane in sorted(tuple(sorted(s)) for s in point_planes):
        inside = tuple(i for i, line in enumerate(lines) if set(line) <= set(plane))
        if len(inside) != 7:
            raise ValueError("wrong number of lines in a plane")
        planes.append((plane, inside))
    return Geometry(points, lines, through, tuple(planes), tuple(pairs))


def check_support(table, geom, weighted):
    weights = form_weights(table)
    if set(weights[1:]) - {4, 8, 12, 16, 20}:
        raise ValueError("invalid nonzero word weight")
    covered = {p for plane, _ in geom.planes for p in plane}
    if any(table[p] == 1 and p not in covered for p in geom.points):
        raise ValueError("singleton without a supported plane")
    if any(not geom.pairs[p] and not table[p] for p in range(1, SIZE)):
        raise ValueError("support is not 1-saturating")
    if weighted and not any(all(table[p] >= 2 for p in line) for line in geom.lines):
        raise ValueError("no heavy supported line")
    if not weighted and any(geom.pairs[p] < 3 * table[p] for p in geom.points):
        raise ValueError("support violates the unweighted degree bound")


def colors(table, geom):
    weights = form_weights(table)
    information = []
    for p in range(SIZE):
        frequencies = Counter(weights[f] for f in range(1, SIZE) if (p & f).bit_count() % 2)
        information.append((table[p], geom.pairs[p], tuple(frequencies[w] for w in (4, 8, 12, 16, 20))))
    return tuple(information)


def isomorphic(a, b):
    """Search exact linear maps using colors only as necessary conditions."""
    if Counter(a) != Counter(b):
        return False
    classes = defaultdict(list)
    for q, color in enumerate(b):
        classes[color].append(q)

    # A rare-color basis reduces search. Lexicographic choices only select
    # the source basis; the algorithm tries every matching target image.
    span = [0]
    basis = []
    for p in sorted(range(1, SIZE), key=lambda p: (len(classes[a[p]]), a[p][0] == 0, p)):
        if p not in span:
            basis.append(p)
            span += [p ^ q for q in span]
    if len(basis) != 8:
        raise ValueError("source frame failed to span")

    def extend(target):
        k = len(target)
        if k == SIZE:
            return True
        for q in classes[a[span[k]]]:
            if q in target:
                continue
            coset = tuple(q ^ s for s in target)
            if all(a[x] == b[y] for x, y in zip(span[k:2*k], coset)):
                if extend(target + coset):
                    return True
        return False

    return a[0] == b[0] and extend((0,))


def point_options(point, degree, incident, caps, lines):
    """List all incident weight vectors with the exact degree and pencil sum."""
    suffix = [0] * (len(incident) + 1)
    directions = []
    for i, line in enumerate(incident):
        # Either endpoint represents the same direction modulo point.
        directions.append(next(p for p in lines[line] if p != point))
        j = len(incident) - i - 1
        suffix[j] = suffix[j + 1] + caps[incident[j]]
    choices = []
    current = []

    def visit(index, remaining, pencil):
        if index == len(incident):
            if remaining == 0 and pencil in (0, point):
                choices.append(tuple(current))
            return
        for weight in range(max(0, remaining - suffix[index + 1]),
                            min(remaining, caps[incident[index]]) + 1):
            current.append(weight)
            visit(index + 1, remaining - weight,
                  pencil ^ directions[index] if weight % 2 else pencil)
            current.pop()

    visit(0, degree, 0)
    return choices


def search(table, geom, weighted):
    # At a simple point, the only partition of degree 3 with zero pencil sum
    # is three distinct weight-one lines, making this cap necessary.
    caps = [3 * min(table[p] for p in line) if weighted and all(table[p] >= 2 for p in line) else 1
            for line in geom.lines]
    incident = [tuple(sorted(geom.through[p])) for p in geom.points]
    uses = [[(j, row.index(i)) for j, row in enumerate(incident) if i in row]
            for i in range(len(geom.lines))]
    original = [
        point_options(p, 3 * table[p], row, caps, geom.lines)
        for p, row in zip(geom.points, incident)
    ]
    nodes = 0
    degree_pencil = 0
    admissible = 0
    plane_free = 0

    def visit(domains):
        nonlocal nodes, degree_pencil, admissible, plane_free
        nodes += 1
        if any(not rows for rows in domains):
            return
        changed = True
        while changed:
            changed = False
            for use in uses:
                allowed = set.intersection(*({v[k] for v in domains[j]} for j, k in use))
                if not allowed:
                    return
                for j, k in use:
                    old = domains[j]
                    domains[j] = [row for row in old if row[k] in allowed]
                    changed |= len(domains[j]) != len(old)

        _, branch = min(
            ((len(rows), j) for j, rows in enumerate(domains) if len(rows) > 1),
            default=(1, None),
        )
        if branch is not None:
            for row in domains[branch]:
                child = domains.copy()
                child[branch] = [row]
                visit(child)
            return

        weights = [domains[j][0][k] for (j, k), *_ in uses]
        degree_pencil += 1
        if weighted and max(weights, default=0) < 2:
            return
        admissible += 1
        if all(not all(weights[i] for i in lines) for _, lines in geom.planes):
            plane_free += 1

    visit(original)
    return {
        "lines": len(geom.lines),
        "planes": len(geom.planes),
        "nodes": nodes,
        "degree_pencil_solutions": degree_pencil,
        "required_multiplicity_solutions": admissible,
        "plane_free": plane_free,
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("branch", choices=("simple", "weighted"))
    parser.add_argument("reference", type=Path)
    parser.add_argument("additional", nargs="*", type=Path)
    args = parser.parse_args()
    start = time.monotonic()
    weighted = args.branch == "weighted"
    reference = read_tables(args.reference)
    expected = 3 if weighted else 6
    if len(reference) != expected:
        raise ValueError(f"expected {expected} reference classes")
    reference_colors = []
    for i, table in enumerate(reference, 1):
        geom = geometry(table)
        check_support(table, geom, weighted)
        signature = colors(table, geom)
        if any(isomorphic(signature, old) for old in reference_colors):
            raise ValueError("isomorphic reference tables")
        reference_colors.append(signature)
        result = search(table, geom, weighted)
        print("class", i, result)
        if result["plane_free"]:
            raise ValueError("admissible plane-free assignments found")

    for path in args.additional:
        hits = Counter()
        for table in read_tables(path):
            geom = geometry(table)
            check_support(table, geom, weighted)
            signature = colors(table, geom)
            matching = [i for i, old in enumerate(reference_colors, 1) if isomorphic(signature, old)]
            if len(matching) != 1:
                raise ValueError(f"unique reference class not found in {path}")
            hits[matching[0]] += 1
        if set(hits) != set(range(1, expected + 1)):
            raise ValueError(f"missing reference classes in {path}")
        print(path, "representatives", sum(hits.values()), "class counts", sorted(hits.items()))
    print("seconds", round(time.monotonic() - start, 3))


if __name__ == "__main__":
    main()
