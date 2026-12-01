"""Verify complete, decisive weighted solver logs against their coordinate inputs."""
from itertools import combinations
from pathlib import Path
import argparse
import json


def check(input_path, trace_path):
    groups = json.loads(input_path.read_text())
    unvisited = {(int(rank), index) for rank, rows in groups.items() for index in range(len(rows))}
    count = len(unvisited)
    if not count:
        raise ValueError('Empty candidate list')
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
            if entry['status'] != expected or entry['witness'] is not None:
                raise ValueError(f'{key}: expected {expected}, found {entry["status"]}')
    if unvisited:
        raise ValueError(f'{len(unvisited)} missing indices')
    print(f'{trace_path.name}: verified all {count} terminal outcomes')


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('input', type=Path)
    parser.add_argument('trace', type=Path)
    args = parser.parse_args()
    check(args.input, args.trace)
