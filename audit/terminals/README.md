# Terminal outcomes

The file `five.log` records geometric terminal checks on the coordinates obtained independently by `audit/types/replay.py`. Apply `leave/leave_no_plane.py` and `weighted/all_weighted.py` to the same regenerated JSON, as described in the root README. Confirm that the ordinary terminal verdict is false for every row and the weighted test rules out every type on a repeatable line. The file `small.log` records these two checks for each of the archived lists at deficiencies 1, 2, 3 and 4, in that order.

For each weighted CP-SAT search, run `python3 audit/terminals/check_trace.py CANDIDATES.json TRACE.jsonl`. The trace check requires one decisive outcome per input, with a skipped row allowed exactly when its point weights make a repeated line impossible. Missing, duplicate, unknown and feasible outcomes fail. It verifies the structure and verdicts in the trace. The separate integer-branching calculation verifies the mathematical exclusions.
