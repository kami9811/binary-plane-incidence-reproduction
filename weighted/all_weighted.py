"""Check all heavy-line types by binary elimination and exact branching."""
from collections import Counter, defaultdict
from itertools import combinations
from pathlib import Path
import argparse
from concurrent.futures import ProcessPoolExecutor
import json
import time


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
            planes.add(sum(1 << lookup[tuple(sorted((x, y, x ^ y)))]
                           for x, y in combinations(sorted(points), 2) if y < x ^ y))
    assert all(plane.bit_count() == 7 for plane in planes)
    return support, lines, masks, planes


def rows_of_sections(s, support, lines):
    masks = [sum(1 << point for point in support if not (point & form).bit_count() % 2)
             for form in range(len(s))]
    sections = set()
    for u, v in combinations(range(len(s)), 2):
        if (u == 0 and len(s) < 128) or (u != 0 and v < u ^ v):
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
        return [((chosen>>i)&1) for i in range(len(lines))] if all(v == 0 for v in budgets.values()) and all((delta-w+2*(chosen & mask).bit_count())%8==0 for w,mask in sections) else None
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

    values = [0] * len(lines)
    def branch(k, active, shift_parity, total_shift):
        if any(budget and not (point_masks[p] & remaining_masks[k]) for p, budget in budgets.items()):
            return None
        if any((shift_parity & mask).bit_count() % 2 != parity for mask, parity in section_by_end[k]):
            return None
        if k == len(options):
            return [((chosen >> i) & 1) + 2*values[i] for i in range(len(lines))]
        index = options[k]
        points = lines[index]
        for value in range(min(budgets[p] for p in points) + 1):
            values[index]=value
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
    if s[0] or sum(s) != 7 * delta:
        raise ValueError("The total point weight must be seven times the deficiency")
    support, lines, point_masks, planes = rows_of_geometry(s)
    sections = list(rows_of_sections(s, support, lines))
    system = parity_system(s, delta, support, lines, point_masks, sections)
    if system is None:
        return 'PARITY', 0, None
    particular, kernel = system
    n = len(kernel)
    for index in range(1 << n):
        chosen = particular if not index else chosen ^ kernel[(index & -index).bit_length() - 1]
        result=shifts_for_parity(s, delta, support, lines, planes, point_masks, sections, chosen)
        if result is not None:
            witness = {"point_multiplicities": s,
                       "marked_lines": [(line, value) for line, value in zip(lines, result) if value]}
            return 'FEASIBLE', n, witness
    return 'BRANCH', n, None


def check_type(task):
    rank, index, s, delta = task
    outcome, freedom, witness = check(s, delta)
    return rank, index, outcome, freedom, witness


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("input", type=Path)
    parser.add_argument("output", type=Path, help="Write one decision per line in JSON.")
    parser.add_argument("--workers", type=int, default=4)
    parser.add_argument("--expected-heavy", type=int)
    parser.add_argument("--delta", type=int, help="Check that each input type has total point weight 7 times this deficiency.")
    args = parser.parse_args()
    data = json.loads(args.input.read_text())
    tasks = []
    for rank, rows in data.items():
        for i, s in enumerate(rows):
            delta, remainder = divmod(sum(s), 7)
            if s[0] or remainder or delta <= 0 or (args.delta is not None and delta != args.delta):
                raise ValueError(f"Rank {rank}, row {i}: invalid point weight for the requested deficiency")
            heavy = {p for p, n in enumerate(s) if p and n >= 2}
            if any(a ^ b in heavy for a, b in combinations(heavy, 2)):
                tasks.append((int(rank), i, s, delta))
    if args.expected_heavy is not None and len(tasks) != args.expected_heavy:
        raise SystemExit(f"Expected {args.expected_heavy} heavy-line candidates; found {len(tasks)}")

    counts = Counter()
    start = time.monotonic()
    with args.output.open("w") as out, ProcessPoolExecutor(max_workers=args.workers) as pool:
        for n, (rank, i, status, freedom, witness) in enumerate(pool.map(check_type, tasks, chunksize=8), 1):
            counts[status] += 1
            row = [rank, i, status, freedom]
            if witness is not None:
                row.append(witness)
            out.write(json.dumps(row) + "\n")
            if n % 500 == 0 or witness is not None:
                out.flush()
                elapsed = round(time.monotonic() - start, 2)
                print("PROGRESS", n, dict(counts), "seconds", elapsed, flush=True)
    print("COMPLETE", len(tasks), dict(counts), "seconds", round(time.monotonic() - start, 2), flush=True)
    if counts["FEASIBLE"]:
        raise SystemExit("At least one type has a weighted terminal solution")


if __name__ == "__main__":
    main()
