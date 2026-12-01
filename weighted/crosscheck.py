"""Check the initially feasible weighted cases by binary elimination and exact branching."""
from collections import Counter, defaultdict
from itertools import combinations
from pathlib import Path
import argparse
import json
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from audit.terminals.check_trace import check as check_trace


def rows_of_geometry(s):
    support = [point for point, count in enumerate(s) if point and count]
    support_set = set(support)
    lines = sorted({(a, b, a ^ b) for a, b in combinations(support, 2)
                    if a ^ b > b and a ^ b in support_set})
    masks = {point: sum(1 << index for index, line in enumerate(lines) if point in line)
             for point in support}
    lookup = dict(zip(lines, range(len(lines))))
    planes = set()
    for a, b, c in combinations(support, 3):
        if a ^ b == c:
            continue
        points = {a, b, c, a ^ b, a ^ c, b ^ c, a ^ b ^ c}
        if points <= support_set:
            indices = {lookup[tuple(sorted((x, y, x ^ y)))]
                       for x, y in combinations(sorted(points), 2) if y < x ^ y}
            assert len(indices) == 7
            mask = sum(1 << index for index in indices)
            assert mask.bit_count() == 7
            planes.add(mask)
    return support, lines, masks, planes


def rows_of_sections(s, support, lines):
    masks = [sum(1 << point for point in support if not (point & form).bit_count() % 2)
             for form in range(len(s))]
    sections = set()
    for u, v in combinations(range(len(s)), 2):
        if u == 0 or v < u ^ v:
            sections.add(masks[u] & masks[v])
    row_masks = [sum(1 << point for point in line) for line in lines]
    for section in sorted(sections):
        weight = sum(s[p] for p in support if section >> p & 1)
        line_mask = sum(1 << i for i, mask in enumerate(row_masks) if mask & section == mask)
        yield weight, line_mask


def elimination(equations, width):
    basis = {}
    for row, rhs in equations:
        while row:
            column = row.bit_length() - 1
            if column not in basis:
                basis[column] = (row, rhs)
                break
            other, value = basis[column]
            row, rhs = row ^ other, rhs ^ value
        else:
            if rhs:
                return None
    free = [i for i in range(width) if i not in basis]
    ordered = [basis[p] for p in sorted(basis)]

    def backsolve(bits, particular):
        for row, rhs in ordered:
            if (row & bits).bit_count() % 2 != rhs * particular:
                bits ^= 1 << (row.bit_length() - 1)
        return bits

    particular = backsolve(0, 1)
    kernel = [backsolve(1 << i, 0) for i in free]
    return particular, kernel


def parity_system(s, delta, support, lines, point_masks, sections):
    equations = [(point_masks[p], s[p] % 2) for p in support]
    rank = len(s).bit_length() - 1
    for p in support:
        for u in (1 << i for i in range(rank) if not (p >> i & 1)):
            equations.append((sum(1 << i for i, line in enumerate(lines)
                                  if p in line and any(u & x for x in line)), 0))
        upper = 1 << (p.bit_length() - 1)
        for i in range(rank):
            if not p >> i & 1 or 1 << i == upper:
                continue
            u = upper | (1 << i)
            equations.append((sum(1 << j for j, line in enumerate(lines)
                                  if p in line and any((u & x).bit_count() % 2 for x in line)), 0))
    for weight, line_mask in sections:
        if (weight - delta) % 2:
            return None
        equations.append((line_mask, ((weight - delta) // 2) % 2))
    return elimination(equations, len(lines))


def shifts_for_parity(s, delta, support, lines, planes, point_masks, sections, chosen):
    if any(plane & chosen == plane for plane in planes):
        return None
    budgets = {}
    for point in support:
        residual = 3 * s[point] - (point_masks[point] & chosen).bit_count()
        if residual < 0 or residual % 2 or (s[point] == 1 and residual):
            return None
        budgets[point] = residual // 2
    options = sorted(
        (i for i, line in enumerate(lines) if all(budgets[p] for p in line)),
        key=lambda i: (-sum(budgets[p] for p in lines[i]), i),
    )
    if not options:
        return None
    remaining_masks = [0] * (len(options) + 1)
    for k in reversed(range(len(options))):
        remaining_masks[k] = remaining_masks[k + 1] | (1 << options[k])
    section_parity = [
        (mask & remaining_masks[0], ((weight - delta - 2 * (chosen & mask).bit_count()) // 4) % 2)
        for weight, mask in sections
    ]
    if elimination(section_parity, len(lines)) is None:
        return None
    section_by_end = defaultdict(list)
    for mask, parity in set(section_parity):
        end = max((k for k, i in enumerate(options) if mask >> i & 1), default=-1)
        section_by_end[end + 1].append((mask, parity))

    def branch(k, active, shift_parity, total_shift):
        if any(budget and not (point_masks[p] & remaining_masks[k]) for p, budget in budgets.items()):
            return None
        if any((shift_parity & mask).bit_count() % 2 != parity for mask, parity in section_by_end[k]):
            return None
        if k == len(options):
            return active if total_shift else None
        index = options[k]
        points = lines[index]
        for value in range(min(budgets[p] for p in points) + 1):
            new_active = active | (1 << index) if value else active
            if value and any(new_active & plane == plane for plane in planes):
                continue
            for p in points:
                budgets[p] -= value
            answer = branch(k + 1, new_active, shift_parity | (value % 2) << index, total_shift + value)
            for p in points:
                budgets[p] += value
            if answer is not None:
                return answer
        return None

    return branch(0, chosen, 0, 0)


def check(s, delta):
    support, lines, point_masks, planes = rows_of_geometry(s)
    sections = list(rows_of_sections(s, support, lines))
    system = parity_system(s, delta, support, lines, point_masks, sections)
    if system is None:
        return 'PARITY', 0
    particular, kernel = system
    n = len(kernel)
    for index in range(1 << n):
        chosen = particular if not index else chosen ^ kernel[(index & -index).bit_length() - 1]
        if shifts_for_parity(s, delta, support, lines, planes, point_masks, sections, chosen) is not None:
            return 'FEASIBLE', n
    return 'BRANCH', n


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('input', type=Path)
    parser.add_argument('trace', type=Path)
    parser.add_argument('--delta', type=int, help='check the deficiency inferred from the point weights')
    args = parser.parse_args()
    data = json.loads(args.input.read_text())
    weights = {sum(s) for rows in data.values() for s in rows}
    if len(weights) != 1:
        raise ValueError('The trace must describe one deficiency.')
    delta, remainder = divmod(weights.pop(), 7)
    if remainder or delta <= 0 or (args.delta is not None and args.delta != delta):
        raise ValueError('Point weights do not match the requested deficiency.')
    check_trace(args.input, args.trace, allow_witnesses=True)
    checked = Counter()
    size = Counter()
    for line in args.trace.read_text().splitlines():
        row = json.loads(line)
        if row['initial'] not in ('FEASIBLE', 'OPTIMAL'):
            continue
        outcome, freedom = check(data[str(row['rank'])][row['index']], delta)
        assert (outcome == 'FEASIBLE') == (row['status'] in ('FEASIBLE', 'OPTIMAL')), row
        checked[outcome] += 1
        size[freedom] += 1
    print('Rechecked initially feasible cases:', dict(checked))
    print('Remaining parity nullities:', dict(sorted(size.items())))


if __name__ == '__main__':
    main()
