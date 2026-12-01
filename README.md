# Reproducing the binary plane results

The full replay used Python 3.12.14, igraph 1.0.0, OR-Tools 9.15.6755 and a C++17 compiler invoked as `c++`. The small standalone verifiers use only the Python standard library (Python 3.10 or later). For the full replay, install the two Python packages listed in `requirements.txt` in your Python environment. The generators use temporary directories. Supply `--directory` to retain their detailed outputs in a named location; use a new directory when checking a run from rank zero.

## Quick construction and terminal checks

```sh
python cover/construct.py
python cover/verify.py
python cover/enumerate_switches.py
python check_fourspace.py
python check_both_signs.py
python rank8/check_lines_linear.py rank8/weak-rank8-six.txt
python weighted8/check_rank8_three.py
```

The construction and incidence check validate 393 planes on all 2667 lines. The exchange enumeration classifies all 480 admissible eight-graph deletion sets and checks the restrictions on compatible scales used in the local optimality proof. The four-space checker enumerates 2,985 labeled obstructions at weight 42 and eight linear orbits. The dimension-thirteen checker validates 8190 nonzero exponent differences for a full system and finds the same 42 marked lines for the 1,597,239-plane packing and the 1,597,251-plane cover. The two terminal checks verify the six ordinary and three weighted rank-eight representative types, respectively. These terminal checks take seconds and use precomputed representatives.

## Ordinary classifications

```sh
scratch=$(mktemp -d)
python leave/replay.py --directory "$scratch/three"
python leave/four.py --directory "$scratch/four" --workers 3
python leave/five.py --directory "$scratch/five" --workers 3
python rank8/replay_rank8.py --variant maximum --cp-sat --directory "$scratch/rank8" --workers 3
```

The first three commands retain 35, 692 and 26,649 ordinary terminal types. In the reference environment the first two took roughly 15 seconds and two minutes, while the deficiency-five command took roughly half an hour. Add `--simple-check` to the third command to enumerate the weaker-filter 46,490-type list and verify it by exact branching as well. The separate ordinary rank-eight replay takes several minutes and regenerates 1,670 rank-seven classes and six terminal classes at rank eight. The three variants give the same six classes. The most permissive variant, `--variant all`, took about 25 minutes to regenerate the rank-seven list. See `rank8/README.md` for details.

## Weighted classifications

The files `weighted/data/delta1.json` through `delta4.json` contain precomputed terminal point multisets, and `weighted/data/delta5-rank7.json` contains the 46,490 types from the weaker-filter ordinary traversal through rank seven. All rows use the `2^d`-entry column-vector format including the zero coordinate. The saved lists allow fresh terminal checks without paying the cost of row augmentation.

```sh
scratch=$(mktemp -d)
for d in 1 2 3 4; do
    python weighted/search.py "weighted/data/delta$d.json" "$scratch/weighted$d.json" \
        --delta "$d" --lazy-codim --all --trace "$scratch/weighted$d.jsonl"
done
python weighted/search.py weighted/data/delta5-rank7.json "$scratch/weighted5.json" \
    --delta 5 --lazy-codim --all --trace "$scratch/weighted5.jsonl"
python weighted/crosscheck.py weighted/data/delta5-rank7.json "$scratch/weighted5.jsonl"
python weighted/all_weighted.py weighted/data/delta5-rank7.json "$scratch/weighted5-exact.jsonl" \
    --workers 4 --expected-heavy 27915
python weighted8/replay_weighted8.py --variant relaxed --linear --directory "$scratch/weighted8" --workers 4
```

A type is skipped by the weighted terminal solver if it has no line on three points of weight at least two, because such a type admits only line sets already treated by the ordinary classification. Through rank seven at deficiency five, 18,575 types are skipped and 27,915 ruled out. There are 62 locally feasible weighted cases before codimension-two cuts. The cuts rule out all 62, and the independent binary-elimination and integer-remainder checker confirms each decision. The standalone `weighted/all_weighted.py` allows any plane-free line assignment on a candidate with a heavy line, including assignments with all line weights at most one. Its exclusions therefore apply in particular to assignments with a repeated line. It independently rules out all 27,915 heavy-line types, 7,349 by parity elimination and 20,566 by exact branching. The reference calculations took about 3 minutes on one CP-SAT worker and about 4 minutes on four exact-check workers. The `weighted/results/` directory stores the reference traces, a per-rank manifest, and two abstract line multisets that pass the local test but fail the section congruence.

At weighted rank eight, the broadest replay reconstructs 23,540 rank-six quotient types, 43,909 rank-seven types with the marked quotient conditions, and 18 terminal coordinate representatives of three isomorphism classes. Its runtime in the reference environment was roughly one to two minutes. See `weighted8/README.md` for the three replay variants and their terminal checks.

## Regenerate the weighted inputs

For deficiencies one and two, copy the column-code script to an empty directory and run it with the rank bounds 3 and 7:

```sh
scratch=$(mktemp -d)
cp leave/leave_codes.py "$scratch/"
python "$scratch/leave_codes.py" 1 --dim 3
python "$scratch/leave_codes.py" 2 --dim 7
```

These commands write `leave1_codes.json` and `leave2_codes.json` alongside the copied script. For deficiencies three and four, use `leave3_codes.json` and `leave4_allranks.json` generated by the ordinary replays above. To regenerate the weaker-filter list for deficiency five directly, run:

```sh
python leave/weak_rank7.py --directory "$scratch/weak" --workers 3
```

Use `"$scratch/weak/leave5_weak/candidates.json"` as the input to the weighted rank-seven command. The generator requests effective full-length candidates on the last row, since there are no further lifts in this run. The fresh four-worker traversal took 451 seconds. Independently generated coordinate representatives can have different file hashes. To compare them up to linear coordinates, run:

```sh
python leave/compare_types.py "$scratch/weak/leave5_weak/candidates.json" weighted/data/delta5-rank7.json
```

The numbers of weak-filter terminal types in ranks three through seven are 1, 14, 477, 9998 and 36000.

## Independent checks

- `audit/types/README.md` describes an independent rank-zero generator and exact comparison of the complete weak-filter list through rank seven. To reproduce the terminal checks, feed the newly generated coordinates to both geometric terminal programs. See `audit/terminals/README.md` for exact outcomes and the check on the five archived CP-SAT traces.
- `audit/rank8/README.md` specifies the independent terminal lifts, linear-isomorphism comparisons, and geometric decisions for both rank-eight branches, as well as the scope and results of the fresh prefix traversals.
- `audit/geometry/README.md` describes separate ambient subspace enumeration and the direct 393-plane coordinate check. These programs use the Python standard library.

Verify file integrity with `shasum -a 256 -c SHA256SUMS`.
