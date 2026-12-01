# Independent point-type enumeration for $t=5$

This replay starts at the empty row space of length 35. At terminal ranks one
through seven it retains the full-rank column multisets with no zero columns,
multiplicities at most five, nonzero word weights in $\{4,8,12,16,20\}$, and a
supported three-dimensional subspace through every point of multiplicity one.
A supported subspace has positive multiplicity at each of its nonzero vectors.
The archived representatives are read after generation and are compared against
the regenerated list.

## Coverage

Let $v$ be an admissible column multiset of rank $d+1$, including the projected
zero fiber if present. For a nonzero vector $p$, define the quotient score

$$
J_v(p)=\sum_x v(x)v(x+p).
$$

Choose a nonzero $p$ of largest multiplicity $k$. Among those ties, choose one
maximizing $J_v(p)$. At least one such $p$ exists because the support spans. The
implementation retains all remaining ties. Both choices are invariant under
invertible binary changes of coordinates.

Project modulo $\langle p\rangle$ to obtain the rank-$d$ parent $w$. Each
nonzero parent word weight is an inherited child word weight. If a nonzero
parent point has multiplicity one, it has a unique preimage of multiplicity
one. A supported three-dimensional subspace through this preimage projects
injectively, since a collapse would also put the second point of its fiber in
the support. This proves the singleton condition for $w$. For each singleton,
the intersection of its candidate parent subspaces is a subset of the
projection of any chosen supported child subspace through its preimage. Every
binary relation among the multiplicity-one points in that intersection holds
among their unique preimages, because the inverse of projection on the chosen
subspace is linear. The replay adds these relations to the linear conditions
for the split parities.

Use coordinates in which $p$ is the last unit vector and let $a_x$ be the
number of columns over $x$ with last bit one. Then $a_0=k$. For $x\ne0$ the
allowable interval is

$$
\max(0,w(x)-k)\le a_x\le\min(k,w(x)).
$$

We have $k\le\min(w(0),20)$ because $k$ contributes to the weight of the last
coordinate row. Over any independent family of nonzero occupied fibers we may
require $2a_x\le w(x)$. Adding a previous row to the last row swaps the two
sides of a fiber according to a linear form on $x$, and the values of a linear
form can be chosen independently on that family.

Every admissible new row is orthogonal to the earlier rows, since both rows and
their sum have weight divisible by four. This is the condition
$\sum_x(a_x\bmod 2)x=0$. Together with the singleton relation equations, it is
reduced by binary elimination with one variable per occupied fiber. The split
search enumerates each integer in its interval consistent with these equations
and prunes partial last-row weights above 20. It tests the weight of the new
row and its sum with every old row. Once orthogonality holds, every weight in
that coset is congruent modulo four to that of the new row. The search checks
the child singleton condition and the kernel score directly. At the last rank
$a_0=w(0)$ and $k\le5$ are required, since only terminal types are needed there.

Thus every admissible multiset has an admissible parent of one smaller rank and
all the applied constraints hold after an appropriate change of coordinates.
The construction examines every possible child of each parent representative
subject to those constraints. Each retained child satisfies the defining
conditions, and the terminal multiplicity conditions are imposed directly.
Induction from the single rank-zero object proves coverage.

## Exact equivalence

The replay builds a bipartite graph whose point vertices are the distinct
occupied columns, colored by multiplicity, with the zero column included if
occupied. Form vertices are colored by their total word weight and joined to
point $x$ exactly when their evaluation at $x$ is one. The generator uses the
descending prefix of weight classes through the first class for which the
included forms span the dual. The comparison uses all nonzero forms. Both form
families are intrinsic to the multiset.

A graph isomorphism preserves the colors and the form evaluations. Choose a
basis among the included forms. The corresponding forms in the target are
independent, since a relation among their evaluation vectors would also hold on
the occupied source points, which span. The isomorphism on the occupied
columns is therefore the unique invertible linear map taking their
evaluations in one basis to their evaluations in the other. Conversely a linear
equivalence preserves the graph. The program compares canonical adjacency
matrices and their vertex colors as byte strings, with exact equality. It
records repeated keys before comparing the two sets. It also tests each
generated class for a line whose three nonzero points all have multiplicity at
least two.

The implementation shares the mathematical quotient-and-lift setup with the
manuscript. It uses a different kernel tie criterion, general binary
elimination over fiber split parities, and nauty in place of the original
igraph canonicalization. This check covers the point-type enumeration and
heavy-line filter through rank seven. The line assignments and rank-eight
generation have separate verifiers.

## Replay

Use Python 3.9 or later, a C compiler, a C++17 compiler, and a configured nauty
source tree. The audit used nauty 2.9.1. Configure the tree with
`./configure --enable-tls` before running the command from the package root.

```sh
python3 audit/types/replay.py --nauty /path/to/nauty2_9_1 --workers 3
```

The command builds its own executable in a fresh scratch directory and reports
that path. Each `types-RANK.txt` contains space-separated coordinate
representatives. The replay also writes `candidates.json` in the scratch directory for both terminal solvers (see `audit/terminals/README.md`). The representatives and retained-lift counts may vary with
thread scheduling. The full equivalence check, number of classes and heavy-line
counts are invariant.

The recorded three-worker replay took 69.938 seconds including compilation,
generation and full equivalence comparisons. The unmodified archive had no
duplicates up to linear equivalence, and the symmetric differences were empty
at every rank. See [replay.log](replay.log) for the raw counts and timings.

| Rank | Point types | Types with a line of three weights at least two |
| ---: | ---: | ---: |
| 1 | 0 | 0 |
| 2 | 0 | 0 |
| 3 | 1 | 1 |
| 4 | 14 | 14 |
| 5 | 477 | 473 |
| 6 | 9,998 | 8,403 |
| 7 | 36,000 | 19,024 |
| Total | 46,490 | 27,915 |
