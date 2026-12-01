"""Canonical key for the entire incidence graph of column types and hyperplanes."""
import igraph


def key(t):
    dimension = len(t).bit_length() - 1
    support = [p for p, multiplicity in enumerate(t) if multiplicity]
    # Word vertices encode every linear functional by its one-positions.
    # Color these uniformly, to avoid using a weight basis or cutoff.
    classes = [t[p] for p in support] + [64] * ((1 << dimension) - 1)
    first_word = len(support) - 1
    edges = [(i, first_word + w) for i, p in enumerate(support)
             for w in range(1, 1 << dimension) if (w & p).bit_count() % 2]
    graph = igraph.Graph(len(classes), edges)
    graph.vs["class"] = classes
    canon = graph.permute_vertices(graph.canonical_permutation(color=classes))
    return (bytes(canon.vs["class"]), tuple(sorted(canon.get_edgelist())))
