# Regression test for a temp_frontier (W) aliasing bug across recursion levels.
# find_pivots returned W in a single pooled FastSet shared by every recursion
# depth, so deeper recursive calls overwrote it before recursive_bmssp read it
# back in Step 22. It surfaced mostly with small target_tree_depth (t) values.
# Correctness of BMSSP does not depend on k or t, so every combination must
# return the same, correct distances.

from scgraph import GeoGraph, Graph
from scgraph.utils import hard_round
from bmsspy import Bmssp, BmsspC, has_cpp

us_freeway_graph = GeoGraph.load_geograph("us_freeway").graph

# Minimal graph found by fuzzing: with the bug, k=2 and t=1 left node 10
# unreached (inf instead of 25).
small_graph = [
    {7: 9, 1: 9},
    {9: 9},
    {8: 7, 14: 8},
    {},
    {6: 10},
    {},
    {},
    {2: 7, 12: 4, 13: 1},
    {11: 1},
    {14: 1},
    {},
    {10: 1},
    {4: 1, 3: 9},
    {5: 1},
    {},
]
small_graph_expected = [0, 9, 16, 22, 14, 11, 24, 9, 23, 18, 25, 24, 13, 10, 19]


def eq(a, b):
    fa, fb = float(a), float(b)
    if fa == float("inf") or fb == float("inf"):
        return fa == fb
    return hard_round(6, fa) == hard_round(6, fb)


def test_small_graph_target_tree_depth():
    for k in [1, 2, 3]:
        for t in [1, 2, 3]:
            for use_cd in [False, True]:
                dm = Bmssp(small_graph, use_constant_degree_graph=use_cd).solve(
                    origin_id=0, pivot_relaxation_steps=k, target_tree_depth=t
                )["distance_matrix"]
                assert all(
                    eq(a, b) for a, b in zip(dm, small_graph_expected)
                ), f"k={k} t={t} use_cd={use_cd}"

                if has_cpp():
                    dm_c = BmsspC(
                        small_graph, use_constant_degree_graph=use_cd
                    ).solve(
                        origin_id=0,
                        pivot_relaxation_steps=k,
                        target_tree_depth=t,
                    )[
                        "distance_matrix"
                    ]
                    assert all(
                        eq(a, b) for a, b in zip(dm_c, small_graph_expected)
                    ), f"C++ k={k} t={t} use_cd={use_cd}"


def test_us_freeway_target_tree_depth():
    expected = Graph(us_freeway_graph).get_shortest_path_tree(origin_id=1)[
        "distance_matrix"
    ][: len(us_freeway_graph)]
    for k in [2, 4, 7]:
        for t in [1, 2, 3]:
            dm = Bmssp(us_freeway_graph, use_constant_degree_graph=False).solve(
                origin_id=1, pivot_relaxation_steps=k, target_tree_depth=t
            )["distance_matrix"]
            assert all(eq(a, b) for a, b in zip(dm, expected)), f"k={k} t={t}"

            if has_cpp():
                dm_c = BmsspC(
                    us_freeway_graph, use_constant_degree_graph=False
                ).solve(
                    origin_id=1, pivot_relaxation_steps=k, target_tree_depth=t
                )[
                    "distance_matrix"
                ]
                assert all(
                    eq(a, b) for a, b in zip(dm_c, expected)
                ), f"C++ k={k} t={t}"


if __name__ == "__main__":
    print("\n===============\nTarget Tree Depth (t) Tests:\n===============")
    failed = False
    for name, test in [
        ("Small Graph", test_small_graph_target_tree_depth),
        ("US Freeway", test_us_freeway_target_tree_depth),
    ]:
        try:
            test()
            print(f"{name}: PASS")
        except AssertionError as e:
            failed = True
            print(f"{name}: FAIL ({e})")
    if failed:
        raise Exception("Target Tree Depth (t) test failed")
