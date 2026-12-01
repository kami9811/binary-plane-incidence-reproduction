"""Compare full binary support geometry before a support is chosen."""
from itertools import combinations
from check_cover import subspaces


def main():
    for dim in range(3, 9):
        points = range(1, 1 << dim)
        coordinate_lines = {tuple(sorted((x, y, x ^ y))) for x, y in combinations(points, 2)}
        coordinate_planes = {
            tuple(sorted((x, y, z, x ^ y, x ^ z, y ^ z, x ^ y ^ z)))
            for x, y, z in combinations(points, 3) if x ^ y != z
        }
        assert coordinate_lines == set(subspaces(dim, 2))
        assert coordinate_planes == set(subspaces(dim, 3))
        for plane in coordinate_planes:
            internal = [t for t in combinations(plane, 3) if t in coordinate_lines]
            assert len(internal) == 7
            index = {p: i for i, p in enumerate(plane)}
            masks = [sum(1 << index[p] for p in line) for line in internal]
            assert len(set(masks)) == 7 and all(m.bit_count() == 3 for m in masks)
        print(f'rank {dim}: {len(coordinate_lines)} lines, {len(coordinate_planes)} planes; '
              'exact sets agree, all internal line masks checked.')


if __name__ == '__main__':
    main()
