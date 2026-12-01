# Rank-eight audit for the deficiency-five leave

The audit starts from a length-35 empty row space. It retains the row-weight condition, the supported-plane condition at projected singletons, and the rank-eight fiber saturation bound. It omits projected line parity, projected pencil compatibility, and the mandatory singleton-lift equations from the original classification. These omissions admit six terminal rank-eight multisets up to linear isomorphism. All six are ruled out by checking exact line degrees, pencil sums, and plane-freeness. The audit uses the same mathematical dimension reduction as the original classification.

## Reproduce

Use Python 3.10 or later, python-igraph, and a C++17 compiler. OR-Tools is optional.

```sh
python replay_rank8.py --variant fast
python replay_rank8.py --variant maximum
python replay_rank8.py --variant all
python check_lines_linear.py weak-rank8-six.txt
```

Each replay builds and regenerates from rank zero in a fresh scratch directory. The three variants differ as follows.

| Variant | Projection kernels considered | Exact isomorphism key |
|---|---|---|
| `fast` | Maximum-multiplicity point, then reverse-histogram tie-break | Original spanning-family evaluation graph |
| `maximum` | Any maximum-multiplicity point | Full evaluation graph |
| `all` | Any positive-multiplicity nonzero point, with additional zero-multiplicity directions in the small-rank fallback | Full evaluation graph |

Each variant shares the release C++ split generator through rank seven, and all use the same igraph canonical labeling backend. The `all` variant removes the half-multiplicity bound on a predecessor's zero fiber, the split bounds relative to the kernel multiplicity, and the preferred-kernel condition on the child. The remaining bit orientation at independent column types is a change of basis. The full evaluation graph uses every nonzero form as a vertex, all in one color class. A graph isomorphism preserves all evaluation vectors. Since the support spans the ambient column space, evaluating on it distinguishes forms and identifies their addition. Thus the induced permutation is linear.

## Independent rank-eight extension

`check_last.cpp` is a separate enumerator. It starts with any rank-seven prefix having zero-fiber multiplicity from 1 through 5. All zero-fiber columns acquire the final coordinate 1, because the terminal object has no zero columns. Adding a previous row sets the new bit at a selected coordinate in each of seven independent column types to zero. Permuting coordinates within each repeated type lets us sort the bits in each group. Both operations preserve the multiset up to linear isomorphism and leave all orthogonality equations valid. The program enumerates the affine space of bits by binary elimination, checks every new codeword, and imposes the final multiplicity bound of five. It imposes no preferred projection kernel.

The terminal support tests count actual pairs of distinct support points. For each support point of multiplicity `s` the degree condition requires at least `3s` distinct pairs summing to it. For each nonzero vector outside the support, saturation requires at least one pair summing to it. Each singleton must be in a supported plane, since its three line directions are distinct and sum to zero.

The terminal extension checks every eligible rank-seven prefix. The completed fast run supplied 1,670 rank-seven prefixes, of which 447 had zero-fiber and maximum multiplicities in range. The extension generated 66,110 admissible row-space refinements. The actual-support saturation and degree bounds retained 1,369 and the singleton supported-plane test retained 227 representatives. The original isomorphism key identifies exactly the same six classes as the fast variant's separate direct rank-eight run.

## Exact obstructions

`check_lines_linear.py` uses binary elimination on the point-degree parities and pencil sums, one bit per supported line. At each point the quotient direction is represented by the smaller of the other two vectors on a line, which clears the pivot bit of the point and is linear in the quotient. The affine solution space has dimension at most six for these 227 input representatives. The checker enumerates it and checks each selection for exact degrees and plane-freeness. It finds 120 representatives with no exact-degree selection and 107 for which every exact-degree selection includes a full plane. Among the six classes, one has no exact-degree selection and five always include a full plane. The optional CP-SAT checker independently encodes the parity constraints with integer equalities and reports INFEASIBLE on all 227. Use `--cp-sat` with the replay to include that checker.

The maximum variant regenerated the prefixes in 252 seconds in the audit environment and reproduced all 1,670 rank-seven linear isomorphism classes, with empty symmetric difference against the fast traversal. From its separately chosen representatives, the independent terminal extension found 64,862 refinements, 1,473 passing saturation and degree bounds, and 311 additionally passing singleton support. These 311 representatives again encode exactly the same six rank-eight classes. The linear check found 196 with no exact-degree selection and 115 for which each exact-degree selection includes a plane, with maximum nullity six. CP-SAT ruled out all 311.

The all-positive variant regenerated ranks one through seven in 1,522 seconds. Its rank-seven isomorphism class set equals the 1,670 classes of the earlier runs. The independent last lift found 59,141 refinements with admissible row weights and terminal point multiplicities, of which 1,291 pass the actual-support saturation and degree bounds and 343 also pass singleton support. They again form exactly the same six terminal classes. The linear verifier excludes all 343, with no exact-degree selection on 228 and a full plane in every exact-degree selection on the other 115. The maximum nullity is six. The optional CP-SAT check also rules out all 343. This variant removes the preferred kernel rules at every rank and keeps the full evaluation graph through rank seven.
