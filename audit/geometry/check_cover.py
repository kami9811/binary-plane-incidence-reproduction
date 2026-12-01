"""Regenerate subspaces in reduced row echelon form and check the dimension-seven cover."""
from collections import Counter
from itertools import combinations
import json
from pathlib import Path


def subspaces(dim, rank):
    for pivots in combinations(range(dim), rank):
        free = [(i, j) for i, p in enumerate(pivots)
                for j in range(p + 1, dim) if j not in pivots]
        for filling in range(1 << len(free)):
            basis = [1 << p for p in pivots]
            for k, (i, j) in enumerate(free):
                if filling & (1 << k):
                    basis[i] |= 1 << j
            points = [0]
            for row in basis:
                points += [v ^ row for v in points]
            yield tuple(sorted(points[1:]))


def load_blocks(path):
    rows = json.loads(path.read_text())
    if any(len(row) != 7 or any(type(p) is not int for p in row) for row in rows):
        raise ValueError(f'Invalid plane coordinates in {path}')
    return [tuple(sorted(row)) for row in rows]


def main():
    base = Path(__file__).resolve().parents[2] / 'cover'
    recorded = load_blocks(base / 'blocks.json')
    constructed = load_blocks(base / 'construction393.json')
    all_planes = set(subspaces(7, 3))
    all_lines = set(subspaces(7, 2))
    assert len(all_planes) == 11811 and len(all_lines) == 2667
    assert len(recorded) == len(constructed) == len(set(recorded)) == 393
    assert set(recorded) == set(constructed) <= all_planes
    multiplicity = dict.fromkeys(all_lines, 0)
    for plane in recorded:
        for triple in combinations(plane, 3):
            if triple in multiplicity:
                multiplicity[triple] += 1
    profile = Counter(multiplicity.values())
    assert 0 not in profile and sum(multiplicity.values()) == 393 * 7
    print('Ambient RREF enumeration: 11811 planes, 2667 lines.')
    print('Both coordinate files give precisely the same 393 different planes.')
    print('Number of lines at each covering multiplicity:', sorted(profile.items()))
    print('Total excess:', sum(multiplicity.values()) - len(multiplicity))


if __name__ == '__main__':
    main()
