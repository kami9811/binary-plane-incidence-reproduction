"""Enumerate all degree-six obstructions in the line-plane lattice of F_2^4.

Plane labels are the 15 nonzero vectors in the dual space. The coordinate of
a line is the sum of the three coefficients on its dual line. The proof in
the manuscript bounds these coefficients between -1 and 2.
"""
from collections import Counter
from itertools import combinations, product


def boundary_words():
    lines = [(a, b, a ^ b) for a, b in combinations(range(1, 16), 2) if b < a ^ b]
    words = set()
    for negative in range(1, 16):
        pairs = [(x, x ^ negative) for x in range(1, 16) if x < x ^ negative]
        assert len(pairs) == 7
        for values in product(range(-1, 3), repeat=7):
            word = [0] * 16
            word[0], word[negative] = 2, -1
            for (x, y), value in zip(pairs, values):
                word[x], word[y] = value, 1 - value
            if all(word[a] + word[b] + word[c] >= 0 for a, b, c in lines):
                assert sum(word[1:]) == 6
                words.add(tuple(word))
    return words


def linear_orbits(words):
    # Elementary transvections generate GL(4,2) and are involutions.
    actions = [
        [p ^ ((p >> i & 1) << j) for p in range(16)]
        for i in range(4) for j in range(4) if i != j
    ]
    unseen = set(words)
    sizes = []
    while unseen:
        start = unseen.pop()
        stack = [start]
        size = 0
        while stack:
            word = stack.pop()
            size += 1
            for action in actions:
                other = tuple(word[p] for p in action)
                if other in unseen:
                    unseen.remove(other)
                    stack.append(other)
        sizes.append((start.count(-1), size))
    return sorted(sizes)


if __name__ == "__main__":
    words = boundary_words()
    labels = Counter(word.count(-1) for word in words)
    orbits = linear_orbits(words)
    assert labels == {1: 1920, 2: 840, 4: 210, 8: 15}
    assert Counter(n for n, _ in orbits) == {1: 4, 2: 2, 4: 1, 8: 1}
    print("Labeled line multisets by number of negative coefficients:", dict(labels))
    print("GL(4,2) orbits as (negative coefficients, orbit size):", orbits)
