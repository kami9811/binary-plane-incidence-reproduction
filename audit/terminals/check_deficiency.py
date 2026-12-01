"""Exercise the weighted terminal solver on a small exclusion and a known witness."""
import json
import sys
from itertools import combinations
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "weighted"))
from all_weighted import check


def main():
    data = json.loads((ROOT / "weighted/data/delta2.json").read_text())
    tested = 0
    for rows in data.values():
        for points in rows:
            heavy = {p for p, n in enumerate(points) if p and n >= 2}
            if any(a ^ b in heavy for a, b in combinations(heavy, 2)):
                assert check(points, 2)[0] == "BRANCH"
                try:
                    check(points, 5)
                except ValueError:
                    pass
                else:
                    raise AssertionError("Mismatched deficiency accepted")
                tested += 1
    assert tested == 2

    # In the binary four-space give each line through point 1 weight six.
    points = [0, 14] + [2] * 14
    status, _, witness = check(points, 6)
    assert status == "FEASIBLE"
    expected = {tuple(sorted((1, p, 1 ^ p))) for p in range(2, 16)}
    assert {tuple(sorted(line)): value for line, value in witness["marked_lines"]} == {
        line: 6 for line in expected
    }
    print("Two deficiency-two exclusions and the weight-42 witness verified.")


if __name__ == "__main__":
    main()
