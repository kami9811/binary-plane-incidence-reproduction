# Terminal outcomes

The file `five.log` records geometric terminal checks on the coordinates obtained independently by `audit/types/replay.py`. From the release root, regenerate the types and pass their coordinates to both decision programs:

```sh
scratch=$(mktemp -d)
python3 audit/types/replay.py --nauty /path/to/configured/nauty --directory "$scratch/types"
python3 leave/leave_no_plane.py "$scratch/types/candidates.json" --workers 2
python3 weighted/all_weighted.py "$scratch/types/candidates.json" "$scratch/weighted.jsonl" --delta 5 --expected-heavy 27915
```
 Confirm that the ordinary terminal verdict is false for every row and the weighted test rules out every type on a repeatable line. The file `small.log` records these two checks for each of the archived lists at deficiencies 1, 2, 3 and 4, in that order.

For the small weighted checks, use each list's actual deficiency (the checker also infers it from the total point weight and rejects mismatches). From the archive root, for example:

```sh
python3 weighted/all_weighted.py weighted/data/delta2.json /tmp/weighted-delta2.jsonl --delta 2 --expected-heavy 2
```

At deficiencies 1 through 4 respectively, the numbers excluded directly by parity are 0, 0, 3, 75. The numbers excluded after integer branching are 0, 2, 14, 318. No feasible assignment remains. The deficiency-five classification is recorded separately in `five.log`. Run `python3 audit/terminals/check_deficiency.py` to test a wrong-deficiency rejection and recover the seven lines of weight six in the four-space construction (total weight 42).

For each weighted CP-SAT search, run `python3 audit/terminals/check_trace.py CANDIDATES.json TRACE.jsonl`. The trace check requires one decisive outcome per input, with a skipped row allowed exactly when its point weights make a repeated line impossible. Missing, duplicate, unknown and feasible outcomes fail. It also checks initial statuses against the cut counts. For the complete 46,490-type run it requires 9, 35, 15 and 3 locally feasible types in ranks 4, 5, 6 and 7. The archived trace records solver verdicts and cut counts; fresh local solutions are obtained by rerunning the solver. The separate integer-branching calculation verifies the mathematical exclusions.
