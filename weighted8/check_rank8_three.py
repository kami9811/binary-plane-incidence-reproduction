"""Validate the three stored weighted rank-eight terminal representatives."""
from collections import Counter
from pathlib import Path

from terminal_linear import verify

CERTIFICATE = Path(__file__).with_name("rank8-three-certificate.txt")


def main():
    rows = [tuple(map(int, line.split()))
            for line in CERTIFICATE.read_text().splitlines() if line.strip()]
    assert len(rows) == len(set(rows)) == 3
    results = Counter(verify(row) for row in rows)
    assert results == {("parity", 0): 2, ("exact infeasible", 0): 1}
    print("PASS: 3 weighted rank-eight types;", dict(results))


if __name__ == "__main__":
    main()
