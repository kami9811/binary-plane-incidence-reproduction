"""Verify complete, decisive weighted solver logs against their coordinate inputs."""
from collections import Counter
from itertools import combinations
from pathlib import Path
import argparse
import json


def check(input_path, trace_path, *, allow_witnesses=False):
    groups = json.loads(input_path.read_text())
    unvisited = {(int(rank), index) for rank, rows in groups.items() for index in range(len(rows))}
    count = len(unvisited)
    if not count:
        raise ValueError('Empty candidate list')
    population = {int(rank): len(rows) for rank, rows in groups.items() if rows}
    standard_five = population == {3: 1, 4: 14, 5: 477, 6: 9998, 7: 36000}
    initially_feasible = Counter()
    with trace_path.open() as stream:
        for line_number, line in enumerate(stream, 1):
            entry = json.loads(line)
            key = (entry['rank'], entry['index'])
            if key not in unvisited:
                raise ValueError(f'Unexpected or repeated index on line {line_number}: {key}')
            unvisited.remove(key)
            row = groups[str(key[0])][key[1]]
            heavy = {p for p in range(1, len(row)) if row[p] >= 2}
            repeatable = any((x ^ y) in heavy for x, y in combinations(heavy, 2))
            expected = 'INFEASIBLE' if repeatable else 'SKIPPED'
            initial = entry['initial']
            cuts = entry['cuts']
            if type(cuts) is not int or cuts < 0:
                raise ValueError(f'{key}: invalid number of cuts {cuts}')
            solved = entry['status'] in ('FEASIBLE', 'OPTIMAL')
            if initial in ('FEASIBLE', 'OPTIMAL'):
                if not repeatable or (not solved and not cuts):
                    raise ValueError(f'{key}: initial solution requires cuts before exclusion')
                initially_feasible[key[0]] += 1
            elif initial != expected or cuts:
                raise ValueError(f'{key}: inconsistent initial status or cut count')
            if allow_witnesses and solved and repeatable and initial in ('FEASIBLE', 'OPTIMAL') and entry['witness'] is not None:
                continue
            if entry['status'] != expected or entry['witness'] is not None:
                raise ValueError(f'{key}: expected {expected}, found {entry["status"]}')
    if unvisited:
        raise ValueError(f'{len(unvisited)} missing indices')
    if standard_five and initially_feasible != {4: 9, 5: 35, 6: 15, 7: 3}:
        raise ValueError(f'Unexpected initial solutions by rank for the full deficiency-five list: {initially_feasible}')
    print(f'{trace_path.name}: verified all {count} terminal outcomes; initially feasible by rank: {dict(initially_feasible)}')


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('input', type=Path)
    parser.add_argument('trace', type=Path)
    args = parser.parse_args()
    check(args.input, args.trace)
