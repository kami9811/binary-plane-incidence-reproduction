# Rank-eight verification audit

The deficiency-five calculation treats line sets in the ordinary branch and line multisets with a repeated line in the weighted branch. The terminal tests below work on actual supported lines and planes in \(\mathbb F_2^8\). The weighted terminal cases all fail before the codimension-two congruences are used.

## Completeness of the reductions

**Ordinary branch.** If support fails to be 1-saturating, projecting along an unrepresented nonzero vector preserves distinct positive points and every existing line relation. A full plane of selected image lines would therefore lift to a full selected plane. The rank-eight upper bound in the manuscript uses saturation and subtracts duplicate pair representations contributed by already counted support points. At a projection, the subtraction \(3t_i\) is valid because the \(3s(p)\) selected lines incident to a source point \(p\) give distinct unordered pairs whose sum is \(p\). Pairs assigned to distinct source points have distinct sums even when those points share a fiber. Counting the zero vector separately gives the stated zero-fiber expression.

Every nonzero singleton fiber comes from a unique simple point. Its degree-three pencil spans a plane and the projection is injective on that plane. A nonzero kernel vector in the plane would identify the simple point with a different positive point in the same fiber. This proves the supported-plane filter for any sequence of projections. The same argument applies to the weighted branch, because the degree-three condition and quotient-pencil sum force three distinct incident lines of weight one.

**Preferred projection kernels.** Choosing a projection kernel of maximum nonzero point multiplicity, and then maximizing the reverse histogram, is an isomorphism-invariant rule. At least one eligible kernel exists because the support spans the child, and each chosen projection preserves the necessary filters. A preferred kernel with multiplicity \(a_0\) leaves parent zero-fiber weight at least \(a_0\) and bounds each other fiber by \(2a_0\). In the forward split each child part is at most \(a_0\). These are the early parent rejection and symmetric split bounds in the release source. The all-positive variant drops those preferred-kernel restrictions and keeps an ordinary row-basis orientation.

**Code and orientation.** A row of weight divisible by four, orthogonal to every old generator row, gives an entire new coset of weights divisible by four. The augmentation tests the cap of 20 and independence from the old row space. This cap follows from \(3w=2\sum_{L\not\subseteq H}e(L)\leq70\). To orient splits, prescribe the value of a linear form at an independent set of column types, then add that old row to the new one. Any individually specified complements at those types are possible. Sorting coordinates in each equal-column fiber preserves the multiset.

**Weighted marked quotient.** A repeated line has three points of multiplicity at least two. If 1-saturating, the support has at most 32 points. The elementary bound at 31 points and the duplicate-pair bound at 32 points both give fewer than 511 represented nonzero vectors. This yields rank at most eight. Quotient by the span of the marked line. At each rank through six, the zero fiber holds its three points and hence has weight at least six. At rank six its positive source points are exactly the three marked points, and its weight is at most 15. At rank seven the zero fiber is one marked point, of weight two through five, and the other two marked points lie together in a nonzero fiber of weight four through ten. All nonzero rank-seven fibers have weight at most ten. The first marked lift tests these bounds. The second tries every heavy split with both parts at least two. Forgetting the mark during rank-seven isomorphism reduction is safe because the last lift considers every possible mark in each remaining representative. The 401,300 count is for code lifts having at least one such mark, counted once per emitted coordinate split.

The optional weighted saturation bound subtracts a lower bound on duplicate representations. If a fiber holds \(k\) positive points of total multiplicity \(t\), at most \(t-k\) of them are nonsingletons. Singleton points contribute at least three incident directions and others at least one, giving the bound \(5k-2t\). An odd \(t\) forces an odd point and hence at least three directions. The marked line supplies three duplicate pair sums in the zero fiber through rank six. The relaxed traversal omits that projection bound and all projected line parity, projected pencil compatibility, and mandatory singleton-lift equations.

## Computations and independence

- The rank-zero replays use the released C++ prefix split source and Python orchestration. This audit supplies a different isomorphism implementation in `canonical.c`, which uses nauty 2.9.1. It builds an incidence graph of positive-multiplicity columns with all nonzero forms, colors the columns by multiplicity and the forms by weight, and chooses a spanning frame from the canonical column order. It returns the actual multiset in that frame. The full evaluation graph determines the dual space because the support spans and the evaluation rows are closed under binary addition after adjoining the zero row. The original igraph keys and the new nauty keys share this evaluation-incidence principle.
- `split_last.cpp` implements the final lift separately from both released C++ last-lift routines. It directly branches on integer split sizes and computes parity at seven pivot column types from the XOR syndrome of the others. It orients each pivot split by choosing the smaller half, builds old row words independently, and tests terminal support by pair counts and plane cosets. For the weighted input, an empty projected fiber needs pairs enough to cover its two rank-eight points. Checking this coarse upper bound eliminated all but 155 of the 43,909 prefixes. The rank-seven input comes from the fresh prefix replay and is shared.
- `terminal_domains.py` independently reconstructs line and plane geometry. It lists incident integer-weight assignments at each point with exact degree and zero quotient-pencil sum, then propagates agreement across the three points on each line. When propagation leaves multiple choices it enumerates all of them. It tests whether every line of a supported plane has positive weight. Summing the exact point degrees forces total line weight 35. Terminal comparison uses explicit \(\mathrm{GL}(8,2)\) map search with weight and pair-sum fingerprints as necessary conditions. Every compatible basis image is considered; matching all point colors guarantees equality of the multiplicities. This calculation depends on the Python standard library and uses exact integer compatibility and quotient XOR checks.
- `compare_prefixes.py` checks class-set equality or inclusion in fresh prefix files using the nauty keys. It also checks 100 sampled keys under fixed-seed coordinate changes. Terminal geometry and class comparison need only Python 3.10 or later.

## Weighted results

All three rows started at rank zero. Counts in the first two degree columns are code lifts and survivors of terminal saturation, with the additional minimum degree test enabled for the fiber and strong variants.

| Run | Rank-six classes | Rank-seven classes | Marked lifts | After saturation | Final coordinate representatives |
|---|---:|---:|---:|---:|---:|
| Relaxed | 23,540 | 43,909 | 401,300 | 414 | 18 |
| Fiber | 525 | 145 | 1,071 | 326 | 18 |
| Strong | 147 | 28 | 771 | 320 | 0 |
| Independent final lift on relaxed prefixes | 23,540 | 43,909 | 475 | 206 | 4 |

The relaxed run produces the six prefix counts \(5,27,193,1519,9360,23540\). Every fiber rank-seven class occurs among the 43,909 relaxed classes. The 18 representatives from each of the relaxed and fiber runs match the three archived classes with multiplicities \((10,4,4)\). The independent lift gives \((2,1,1)\), so it recovers the same three linear types with fewer representatives. The public weighted script's 18 is a labeled-coordinate count for its last-lift implementation.

| Archived class | Supported lines | Supported planes | Exact degree and pencil assignments | With a repeat | Plane-free with a repeat |
|---|---:|---:|---:|---:|---:|
| 1 | 40 | 5 | 1 | 1 | 0 |
| 2 | 50 | 11 | 0 | 0 | 0 |
| 3 | 58 | 11 | 0 | 0 | 0 |

All three terminal domains settled at the first propagation node. OR-Tools 9.15.6755 reported INFEASIBLE on every class, and the released binary-elimination terminal script found two parity failures and one exact failure with affine nullity zero. The relaxed rank-six prefix run took 23 seconds, the first marked lift 59 seconds, and the released last lift 15 seconds on two workers. The independent terminal split run took 37 seconds elapsed and 15 seconds of CPU time on one process. Times are for the audit host with concurrent work.

## Ordinary results

The fresh fast replay matched \(4,19,132,1275,12862,23100,1670\) rank-one to rank-seven classes. The rank-seven generation took 380 seconds on one worker. Its 447 eligible final-lift parents gave 66,110 code lifts, with 1,369 passing saturation and degree bounds and 227 passing singleton geometry. The 227 match the archived classes with multiplicities \((28,8,12,120,24,35)\). The release affine terminal check found 120 without an exact solution and 107 with a full plane in every solution, with maximum affine nullity six. OR-Tools independently gave INFEASIBLE on all 227.

The separate final split enumerator used the same 1,670 freshly generated rank-seven prefixes. Its 447 eligible parents give 12,599 code lifts, 344 after the saturation and degree tests, and 52 after the singleton plane test. Explicit linear maps place these in the same six archived classes with multiplicities \((7,2,2,25,6,10)\). Its runtime was 270 seconds elapsed and 114 seconds of CPU time on one process with concurrent work.

The fresh maximum-only replay took 390 seconds through rank seven on one worker. The full class sets of the fast and maximum-only runs agree in each rank from one through seven. The maximum-only final lift gave 64,862 lifts from 447 eligible parents, 1,473 after saturation and degree, and 311 after singleton geometry. The 311 match the six archived classes with multiplicities \((34,8,20,196,18,35)\). The released affine check found 196 with no exact solution and 115 with a plane in every solution, with maximum nullity six. OR-Tools gave INFEASIBLE on all 311. The fresh fast and all-positive runs also agree on the full class set in each rank from one through six. The extra fresh all-positive replay was cancelled after both independent branches finished. Its rank-seven progress stopped after the last report at 925 of 2,220 batches, and ranks one through six provide the completed comparison for that variant.

| Archived class | Supported lines | Supported planes | Exact degree and pencil assignments | Plane-free |
|---|---:|---:|---:|---:|
| 1 | 45 | 5 | 1 | 0 |
| 2 | 45 | 5 | 1 | 0 |
| 3 | 65 | 20 | 1 | 0 |
| 4 | 53 | 8 | 0 | 0 |
| 5 | 45 | 5 | 1 | 0 |
| 6 | 40 | 6 | 1 | 0 |

The direct domain calculation settled each class at the first propagation node. OR-Tools 9.15.6755 gave INFEASIBLE in each case.

As positive controls for the same terminal domain solver, the weighted local witness tables at \(t=3,4\) yield 28 and 3 plane-free repeated-line assignments before section congruences. These cases also exercise branching beyond the first propagation node.

## Independent generation through rank seven

`independent_prefix.py` starts each branch at the rank-zero multiset `[35]`. It specializes the independent generator in `audit/types/point_types.cpp` using `independent_prefix.patch` in a fresh scratch directory. The integer splitting and parity elimination are from that generator. The rank-eight specialization supplies the projected ordinary saturation calculation and the marked weighted fiber intervals. It uses the same mathematical projection lemmas and the same nauty backend as the preceding prefix cross-checks. Prefix generation uses the highest-weight spanning family of forms. Comparison uses the full evaluation graph for the independently generated tables and the released-generator tables from fresh replays.

At an ordinary step, the search permits every maximum-multiplicity nonzero kernel, determined solely by point multiplicity. It tests nonzero singletons and the projected saturation bound at the child. In the marked branch through rank six it permits the same kernel choices and enforces the zero-fiber condition. In the marked lift to rank seven it admits every division of the old zero fiber into weights two through five and four through ten. Every other fiber of that child has multiplicity at most ten. These bounds are symmetric under the permitted old-row orientation at nonzero independent column types. A true marked quotient at rank seven has an eligible parent obtained by collapsing the image of the two marked points. The relaxed checks use the orthogonality equations, codeword cap, and singleton supports.

The comparison checks the entire prefix class set at each rank, including classes with positive zero-column multiplicity. The file `parents.tsv` records a literal parent row index for each independently generated row. Adding the two halves of a child table recovers precisely its recorded parent in the previous level, with both row indices zero-based. The wrapper also checks the marked split at every rank-seven row. Each `match-<rank>.tsv` gives the independently generated row index for each released-generator representative. These class matches and parent links check reachability from rank zero for every rank-seven class.

| Rank | Ordinary prefix classes | Marked prefix classes |
|---|---:|---:|
| 1 | 4 | 5 |
| 2 | 19 | 27 |
| 3 | 132 | 193 |
| 4 | 1,275 | 1,519 |
| 5 | 12,862 | 9,360 |
| 6 | 23,100 | 23,540 |
| 7 | 1,670 | 43,909 |

The independently generated and released-generator class sets have empty symmetric difference in all 14 comparisons. The parent link checks cover all 39,062 ordinary rows and all 78,553 marked rows. Prefix generation on two workers took about 70 seconds for ordinary and 13 seconds for marked. The independently generated marked rank-seven file fed directly into `split_last.cpp`. Its 155 eligible rows give 475 final lifts, with 206 passing saturation and 4 passing singleton geometry. Explicit linear maps give the same three terminal classes with multiplicities \((2,1,1)\). The independently generated ordinary rank-seven file similarly feeds directly into the separate final split enumerator. Its 447 eligible rows give 12,596 lifts, with 344 passing saturation and degree and 52 passing singleton geometry. Those give the six terminal classes with multiplicities \((7,2,2,25,6,10)\). The difference from the 12,599 lifts on the fast replay's representatives reflects the choice of coordinates and split orientation. The independent terminal degree and pencil checks exclude all nine classes.

Run traces are saved in `independent_prefix.log`, `independent_ordinary_terminal.log`, and `independent_marked_terminal.log`. The completed released-generator replays are in `released_replays.log`. The cancelled optional run is recorded separately in `optional_all_positive_partial.log`.

## Reproduction gap

The released ordinary replay checks all seven prefix class counts and nonemptiness of the terminal file. The released weighted replay checks the terminal coordinate row count. The released terminal scripts report infeasibility, and the weighted script prints its class count. The direct map check adds exact comparison with the archived representative file. It checks pairwise nonisomorphism of the reference classes, coverage of every reference class, and placement of each regenerated row in its unique class.

## Reproduce

Run from the binary-plane-incidence release root. Start with a configured nauty source tree such as nauty 2.9.1. Each replay prints its fresh scratch directory, with a compiled canonical library and intermediate tables. The audit host used Apple clang 21.0.0 and Python 3.12.14 for the checks. The simple-fast and weighted-relaxed orchestration also ran under the host's Python 3.9 since their substituted canonicalization does not use `int.bit_count`.

```sh
python3 audit/rank8/nauty_replay.py /path/to/nauty2_9_1 simple-fast --workers 1
python3 audit/rank8/nauty_replay.py /path/to/nauty2_9_1 simple-maximum --workers 1
python3 audit/rank8/nauty_replay.py /path/to/nauty2_9_1 simple-all --workers 1
python3 audit/rank8/nauty_replay.py /path/to/nauty2_9_1 weighted-relaxed --workers 2
python3 audit/rank8/nauty_replay.py /path/to/nauty2_9_1 weighted-fiber --workers 1
python3 audit/rank8/nauty_replay.py /path/to/nauty2_9_1 weighted-strong --workers 1

python3 audit/rank8/terminal_domains.py simple rank8/weak-rank8-six.txt \
    "$simple/rank8.txt" "$maximum/rank8.txt"
for rank in 1 2 3 4 5 6 7; do
    RANK8_NAUTY_LIBRARY="$simple/canonical.so" python3 audit/rank8/compare_prefixes.py \
        "$simple/leave5_audit/rank$rank.json" "$maximum/leave5_audit/rank$rank.json"
done
python3 audit/rank8/terminal_domains.py weighted weighted8/rank8-three-certificate.txt \
    "$relaxed/rank8.txt" "$fiber/rank8.txt"

RANK8_NAUTY_LIBRARY="$relaxed/canonical.so" python3 audit/rank8/compare_prefixes.py \
    "$fiber/rank7.json" "$relaxed/rank7.json" --subset

c++ -O3 -std=c++17 audit/rank8/split_last.cpp -o "$relaxed/split_last"
python3 - "$relaxed/rank7.json" <<'PYTHON' | "$relaxed/split_last" weighted > "$relaxed/independent.txt"
import json
import sys
from pathlib import Path

for row in json.loads(Path(sys.argv[1]).read_text()):
    print(*row)
PYTHON
python3 audit/rank8/terminal_domains.py weighted weighted8/rank8-three-certificate.txt \
    "$relaxed/independent.txt"
"$relaxed/split_last" simple < "$simple/rank7.txt" > "$simple/independent.txt"
python3 audit/rank8/terminal_domains.py simple rank8/weak-rank8-six.txt "$simple/independent.txt"
```

Set `simple`, `maximum`, `relaxed`, and `fiber` to the scratch paths printed by their replays. For the independent prefix comparison configure nauty with TLS enabled. Its reference arguments identify the scratch directories of the released-generator replays.

```sh
python3 audit/rank8/independent_prefix.py /path/to/nauty2_9_1 \
    --ordinary-reference "$simple" --marked-reference "$relaxed" --workers 2
"$relaxed/split_last" simple < "$independent/ordinary/level-7.txt" > "$independent/ordinary/rank8.txt"
"$relaxed/split_last" weighted < "$independent/marked/level-7.txt" > "$independent/marked/rank8.txt"
python3 audit/rank8/terminal_domains.py simple rank8/weak-rank8-six.txt "$independent/ordinary/rank8.txt"
python3 audit/rank8/terminal_domains.py weighted weighted8/rank8-three-certificate.txt "$independent/marked/rank8.txt"
```

Set `independent` to the scratch path printed by `independent_prefix.py`.
