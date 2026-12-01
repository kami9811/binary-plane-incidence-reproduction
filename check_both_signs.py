"""Check the same 42-line configuration on both sides of the Steiner bound.

Run python3 check_both_signs.py. This uses only the Python standard library.

The source design is the binary S_2(2,3,13) of Braun, Etzion, Ostergard,
Vardy and Wassermann, arXiv:1304.1462v2, equation (4).
https://arxiv.org/abs/1304.1462v2
"""
from collections import Counter
from itertools import combinations, permutations

DIMENSION = 13
FIELD_SIZE = 1 << DIMENSION
ORDER = FIELD_SIZE - 1
MODULUS = (1 << 13) | (1 << 12) | (1 << 10) | (1 << 9) | 1
# Each seed is given by the two exponents used with exponent zero as a basis.
SEEDS = [
    (1, 1249), (7, 1857), (9, 1144), (11, 209), (12, 2181),
    (13, 4821), (17, 291), (20, 1075), (21, 2900), (27, 1190),
    (30, 141), (31, 814), (37, 258), (115, 949), (119, 490),
]
# Images of the 13 standard unit vectors. This sends (1, 2, 177) to (1, 2, 4).
MAP_COLUMNS = (1, 2, 8, 16, 165, 32, 64, 128, 256, 512, 1024, 2048, 4096)


def span(basis):
    points = [0]
    for vector in basis:
        points += [point ^ vector for point in points]
    assert len(points) == len(set(points))
    return frozenset(points[1:])


def lines(points):
    return {tuple(sorted((a, b, a ^ b))) for a, b in combinations(points, 2)}


def field_powers():
    powers = []
    value = 1
    for _ in range(ORDER):
        powers.append(value)
        value <<= 1
        if value >= FIELD_SIZE:
            value ^= MODULUS
    assert value == 1
    assert set(powers) == set(range(1, FIELD_SIZE))
    return powers


def checked_design_lookup(powers):
    logs = {value: exponent for exponent, value in enumerate(powers)}
    difference = {}
    for a, b in SEEDS:
        points = span((1, powers[a], powers[b]))
        exponents = tuple(sorted(logs[point] for point in points))
        for _ in range(DIMENSION):
            for first, second in permutations(exponents, 2):
                gap = (second - first) % ORDER
                assert gap not in difference
                difference[gap] = (exponents, first)
            exponents = tuple((2 * exponent) % ORDER for exponent in exponents)
    # Every ordered pair of distinct nonzero vectors is obtained uniquely by
    # multiplying an ordered pair of the orbit representatives by a power of
    # alpha. In characteristic two, a binary line is the span of any such pair.
    assert set(difference) == set(range(1, ORDER))

    def block_on_line(line):
        a, b, _ = line
        gap = (logs[b] - logs[a]) % ORDER
        exponents, first = difference[gap]
        shift = logs[a] - first
        block = frozenset(powers[(exponent + shift) % ORDER] for exponent in exponents)
        assert len(block) == 7 and set(line) <= block
        return block

    return block_on_line


def coordinates():
    image = [0]
    for column in MAP_COLUMNS:
        image += [value ^ column for value in image]
    assert set(image) == set(range(FIELD_SIZE))
    inverse = [0] * FIELD_SIZE
    for source, target in enumerate(image):
        inverse[target] = source
    return image, inverse


def changed_line_counts(removed, added):
    counts = Counter()
    for planes, change in ((removed, -1), (added, 1)):
        for plane in planes:
            plane_lines = lines(plane)
            assert len(plane_lines) == 7
            for line in plane_lines:
                counts[line] += change
    return {line: change for line, change in counts.items() if change}


def main():
    powers = field_powers()
    block_on_line = checked_design_lookup(powers)
    image, inverse = coordinates()
    source_block = span((1, powers[1], powers[1249]))
    target_block = span((1, 2, 4))
    target_lines = lines(target_block)
    assert frozenset(image[point] for point in source_block) == target_block
    assert all(block_on_line(line) == source_block for line in lines(source_block))

    def image_block_on_line(line):
        preimage = tuple(sorted(inverse[point] for point in line))
        return frozenset(image[point] for point in block_on_line(preimage))

    exchanged = {block_on_line(line) for line in target_lines}
    assert len(exchanged) == 7 and target_block not in exchanged
    assert all(image_block_on_line(line) == target_block for line in target_lines)
    assert all(any(set(line) <= plane for line in target_lines) for plane in exchanged)
    assert all(image_block_on_line(min(lines(plane) & target_lines)) != plane for plane in exchanged)
    assert all(all(block_on_line(line) == plane for line in lines(plane)) for plane in exchanged)

    negative = changed_line_counts(exchanged, [target_block])
    positive = changed_line_counts([target_block], exchanged)
    marked = set(negative)
    assert len(marked) == 42
    assert negative == {line: -1 for line in marked}
    assert positive == {line: 1 for line in marked}
    assert all(len(set(line) & target_block) == 1 for line in marked)

    support = set().union(*(set(line) for line in marked))
    for a, b, c in combinations(support, 3):
        if a ^ b != c:
            assert not lines(span((a, b, c))) <= marked

    ambient_lines = ORDER * (ORDER - 1) // 6
    full_size = ambient_lines // 7
    assert full_size == len(SEEDS) * DIMENSION * ORDER == 1597245
    print(f"PASS: {ORDER - 1} unique nonzero exponent differences certify a full design of {full_size} planes.")
    print(f"PASS: the {full_size - 6}-plane packing and {full_size + 6}-plane cover have the same {len(marked)} marked lines.")
    print("PASS: every other line has multiplicity one and the marked lines contain no complete plane.")


if __name__ == "__main__":
    main()
