"""Search for a plane-free weighted excess meeting the point and pencil constraints."""
from itertools import combinations
from pathlib import Path
import argparse
import hashlib
import json
import time

from ortools.sat.python import cp_model


def candidate_geometry(s):
    support = {x for x in range(1, len(s)) if s[x]}
    lines = sorted({
        tuple(sorted((x, y, x ^ y)))
        for x, y in combinations(support, 2)
        if (x ^ y) in support
    })
    incidence = {x: [] for x in support}
    planes = set()
    for index, line in enumerate(lines):
        for x in line:
            incidence[x].append(index)
    for a, b, c in combinations(support, 3):
        if a ^ b == c:
            continue
        plane = frozenset((a, b, c, a ^ b, a ^ c, b ^ c, a ^ b ^ c))
        if plane <= support:
            planes.add(plane)
    return lines, incidence, planes


def section_tests(s, lines):
    """Distinct constraints induced by codimension-two ambient subspaces.

    Intersecting with the support span allows restrictions of rank 0, 1 or 2.
    Rank-two tests are mandatory within the span. The lower-rank restrictions
    are included to also model embeddings of the span in larger dimensions.
    """
    forms = range(len(s))
    support = [x for x in range(1, len(s)) if s[x]]
    bit = {x: 1 << i for i, x in enumerate(support)}
    zero_sets = [sum(bit[x] for x in support if (x & u).bit_count() % 2 == 0) for u in forms]
    line_masks = [sum(bit[x] for x in line) for line in lines]
    seen = set()
    for u, v in combinations(forms, 2):
        if u and v > (u ^ v):
            continue
        subset = zero_sets[u] & zero_sets[v]
        if subset in seen:
            continue
        seen.add(subset)
        inds = tuple(i for i, mask in enumerate(line_masks) if subset & mask == mask)
        yield u, v, sum(s[x] for x in support if bit[x] & subset), inds


def solve(s, delta, codim, lazy_codim=False):
    lines, incidence, planes = candidate_geometry(s)
    heavy = {i for i, line in enumerate(lines) if min(s[x] for x in line) >= 2}
    if not heavy:
        return None, 'SKIPPED', 'SKIPPED', 0
    model = cp_model.CpModel()
    maximum = {i: 3 * min(s[x] for x in line) for i, line in enumerate(lines) if i in heavy}
    multiplicities = []
    odd = []
    used = []
    duplicates = []
    for i in range(len(lines)):
        positive = model.new_bool_var(f'used_{i}')
        used.append(positive)
        if i not in heavy:
            multiplicities.append(positive)
            odd.append(positive)
            continue
        count = model.new_int_var(0, maximum[i], f'mult_{i}')
        parity = model.new_bool_var(f'odd_{i}')
        duplicate = model.new_bool_var(f'dup_{i}')
        model.add_modulo_equality(parity, count, 2)
        model.add(count >= 1).only_enforce_if(positive)
        model.add(count == 0).only_enforce_if(positive.negated())
        model.add(count >= 2).only_enforce_if(duplicate)
        model.add(count <= 1).only_enforce_if(duplicate.negated())
        multiplicities.append(count)
        odd.append(parity)
        duplicates.append(duplicate)
    model.add_bool_or(duplicates)
    rank = len(s).bit_length() - 1
    true = model.new_constant(1)
    for point, local in incidence.items():
        model.add(sum(multiplicities[i] for i in local) == 3 * s[point])
        pivot = point.bit_length() - 1
        # The quotient representative has pivot bit zero.
        directions = []
        for i in local:
            other = next(x for x in lines[i] if x != point)
            directions.append(other ^ point if other >> pivot & 1 else other)
        for bit in range(rank):
            selected = [odd[i] for i, direction in zip(local, directions) if direction >> bit & 1]
            if selected:
                model.add_bool_xor([*selected, true])
    for plane in planes:
        all_lines = [used[i] for i, line in enumerate(lines) if plane.issuperset(line)]
        assert len(all_lines) == 7
        model.add(sum(all_lines) <= 6)
    def add_section(weight, inds):
        local = sum(multiplicities[i] for i in inds)
        targets = [t for t in range(7 * delta + 1) if (delta - weight + 2 * t) % 8 == 0]
        if targets:
            model.add_linear_expression_in_domain(local, cp_model.Domain.from_values(targets))
        else:
            model.add_bool_or([])

    if codim:
        for _, _, weight, inds in section_tests(s, lines):
            add_section(weight, inds)
    solver = cp_model.CpSolver()
    solver.parameters.num_search_workers = 1
    first_status = None
    sections = None
    cuts = 0
    while True:
        result = solver.solve(model)
        status = solver.status_name(result)
        if first_status is None:
            first_status = status
        if result not in (cp_model.OPTIMAL, cp_model.FEASIBLE):
            return None, status, first_status, cuts
        counts = [solver.value(var) for var in multiplicities]
        if not lazy_codim:
            break
        if sections is None:
            sections = list(section_tests(s, lines))
        violations = [(weight, inds) for _, _, weight, inds in sections
                      if (delta - weight + 2 * sum(counts[i] for i in inds)) % 8]
        if not violations:
            break
        for weight, inds in violations:
            add_section(weight, inds)
        cuts += len(violations)
    assert max(counts) > 1 and sum(counts) == 7 * delta
    for point, local in incidence.items():
        assert sum(counts[i] for i in local) == 3 * s[point]
        xor = 0
        for i in local:
            if counts[i] % 2:
                xor ^= next(x for x in lines[i] if x != point)
        assert xor in (0, point)
    assert all(any(not counts[i] for i, line in enumerate(lines) if plane.issuperset(line)) for plane in planes)
    violation = next((
        {'forms': (u, v), 'point_sum': weight, 'line_sum': sum(counts[i] for i in inds)}
        for u, v, weight, inds in section_tests(s, lines)
        if (delta - weight + 2 * sum(counts[i] for i in inds)) % 8
    ), None)
    return {'point_multiplicities': s, 'marked_lines': [(line, count) for line, count in zip(lines, counts) if count],
            'codim2_first_violation': violation}, status, first_status, cuts


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('input', type=Path)
    parser.add_argument('output', type=Path)
    parser.add_argument('--delta', type=int, default=4)
    filtering = parser.add_mutually_exclusive_group()
    filtering.add_argument('--codim', action='store_true')
    filtering.add_argument('--lazy-codim', action='store_true')
    parser.add_argument('--all', action='store_true', help='Do not stop at the first witness.')
    parser.add_argument('--trace', type=Path)
    args = parser.parse_args()
    input_bytes = args.input.read_bytes()
    data = json.loads(input_bytes)
    weights = {sum(s) for rows in data.values() for s in rows}
    if weights != {7 * args.delta}:
        raise ValueError(f"Input point weights {weights} do not match deficiency {args.delta}.")
    result = {
        'delta': args.delta,
        'codim2_eager': args.codim, 'codim2_lazy': args.lazy_codim,
        'input_sha256': hashlib.sha256(input_bytes).hexdigest(),
        'input_types_by_rank': {rank: len(rows) for rank, rows in data.items()},
        'totals': {}, 'initial_totals': {}, 'cuts': 0, 'witnesses': [],
    }
    trace = args.trace.open('w') if args.trace else None
    started = time.monotonic()
    processed = 0
    for dimension, rows in data.items():
        for index, points in enumerate(rows):
            solution, status, initial, cuts = solve(points, args.delta, args.codim, args.lazy_codim)
            totals = result['totals']
            totals[status] = totals.get(status, 0) + 1
            initial_totals = result['initial_totals']
            initial_totals[initial] = initial_totals.get(initial, 0) + 1
            result['cuts'] += cuts
            if trace:
                trace.write(json.dumps({'rank': int(dimension), 'index': index, 'status': status,
                                        'initial': initial, 'cuts': cuts, 'witness': solution}) + '\n')
            processed += 1
            if solution:
                result['witnesses'].append({'rank': int(dimension), 'index': index, **solution})
                print(f'Witness at ({dimension}, {index}): {solution}', flush=True)
            if processed % 256 == 0:
                if trace:
                    trace.flush()
                elapsed = time.monotonic() - started
                print(f'{processed} cases, rank {dimension} index {index}, {elapsed:.1f}s, '
                      f'initial {initial_totals}, final {totals}', flush=True)
            if solution and not args.all:
                break
        if result['witnesses'] and not args.all:
            break
    if trace:
        trace.close()
    result['seconds'] = round(time.monotonic() - started, 3)
    args.output.write_text(json.dumps(result, indent=2) + '\n')
    print(f'Final counts: {result["totals"]}; initial counts: {result["initial_totals"]}; '
          f'elapsed {result["seconds"]}s; {len(result["witnesses"])} witnesses', flush=True)


if __name__ == '__main__':
    main()
