"""Unit tests for extended Algorithms experiments (AL-007 through AL-031)."""

from __future__ import annotations

import ast
import importlib
import itertools
import pathlib
import random

import pytest
from experiments.algorithms.astar_pathfinding import astar_grid
from experiments.algorithms.binary_search_answer import (
    min_shipping_capacity,
    split_array_min_max_sum,
)
from experiments.algorithms.bridges_articulation import find_bridges_and_articulation
from experiments.algorithms.coin_change_dp import (
    count_coin_combinations,
    min_coins,
    unbounded_knapsack,
)
from experiments.algorithms.convex_hull import convex_hull, polygon_area
from experiments.algorithms.dag_longest_path import dag_longest_path
from experiments.algorithms.edit_distance_ops import apply_ops, edit_distance_with_ops
from experiments.algorithms.floyd_warshall import floyd_warshall, reconstruct_fw_path
from experiments.algorithms.job_sequencing import schedule_jobs_deadlines
from experiments.algorithms.kadane_subarray import kadane_circular_max, kadane_max_subarray
from experiments.algorithms.kmp_search import compute_lps, kmp_search
from experiments.algorithms.linear_sorts import bucket_sort, counting_sort, radix_sort
from experiments.algorithms.lis_patience import lis_length, longest_increasing_subsequence
from experiments.algorithms.manacher_palindrome import longest_palindrome
from experiments.algorithms.matrix_chain_dp import matrix_chain_order
from experiments.algorithms.prim_mst import prim_mst
from experiments.algorithms.quickselect import median, quickselect
from experiments.algorithms.rabin_karp import rabin_karp_search
from experiments.algorithms.reservoir_sampling import fisher_yates_shuffle, reservoir_sample
from experiments.algorithms.sliding_window import (
    longest_unique_substring,
    max_sum_fixed_window,
    min_window_substring,
)
from experiments.algorithms.sweep_line_intervals import (
    merge_intervals,
    peak_overlap,
    total_coverage,
)
from experiments.algorithms.tarjan_scc import tarjan_scc
from experiments.algorithms.two_pointers import three_sum_zero, trap_rainwater, two_sum_sorted
from experiments.algorithms.weighted_intervals_dp import weighted_interval_schedule
from experiments.algorithms.z_algorithm import compute_z_array, z_search

AL_MODULES = [
    ("two_pointers", "AL-007"),
    ("sliding_window", "AL-008"),
    ("kadane_subarray", "AL-009"),
    ("kmp_search", "AL-010"),
    ("rabin_karp", "AL-011"),
    ("z_algorithm", "AL-012"),
    ("manacher_palindrome", "AL-013"),
    ("dag_longest_path", "AL-014"),
    ("astar_pathfinding", "AL-015"),
    ("floyd_warshall", "AL-016"),
    ("prim_mst", "AL-017"),
    ("tarjan_scc", "AL-018"),
    ("bridges_articulation", "AL-019"),
    ("quickselect", "AL-020"),
    ("linear_sorts", "AL-021"),
    ("coin_change_dp", "AL-022"),
    ("matrix_chain_dp", "AL-023"),
    ("lis_patience", "AL-024"),
    ("edit_distance_ops", "AL-025"),
    ("weighted_intervals_dp", "AL-026"),
    ("job_sequencing", "AL-027"),
    ("convex_hull", "AL-028"),
    ("sweep_line_intervals", "AL-029"),
    ("binary_search_answer", "AL-030"),
    ("reservoir_sampling", "AL-031"),
]

REQUIRED_META_KEYS = {
    "id",
    "title",
    "category",
    "problem_statement",
    "explanation",
    "time_complexity",
    "space_complexity",
    "applications",
    "limitations",
    "example_input",
    "example_output",
}

AL_DIR = pathlib.Path("experiments/algorithms")


def _extract_meta_literal(path: pathlib.Path) -> dict:
    tree = ast.parse(path.read_text(encoding="utf-8"))
    for node in tree.body:
        if isinstance(node, ast.Assign):
            for target in node.targets:
                if isinstance(target, ast.Name) and target.id == "EXPERIMENT_META":
                    return ast.literal_eval(node.value)
    raise AssertionError(f"EXPERIMENT_META not found in {path}")


@pytest.mark.parametrize(("stem", "task_id"), AL_MODULES)
def test_al_meta_and_run_experiment(stem: str, task_id: str) -> None:
    meta = _extract_meta_literal(AL_DIR / f"{stem}.py")
    assert set(meta.keys()) == REQUIRED_META_KEYS
    assert meta["id"] == task_id
    assert meta["category"] == "algorithms"
    mod = importlib.import_module(f"experiments.algorithms.{stem}")
    res = mod.run_experiment()
    assert res["status"] == "ok"
    assert res["task_id"] == task_id
    assert res["title"] == meta["title"]


def test_two_pointers_suite() -> None:
    assert two_sum_sorted([1, 3, 5, 7, 11, 14], 18) == (2, 5) or two_sum_sorted(
        [1, 3, 5, 7, 11, 14], 18
    ) == (3, 4)
    assert two_sum_sorted([1, 2, 3], 10) is None
    assert three_sum_zero([-1, 0, 1, 2, -1, -4]) == [(-1, -1, 2), (-1, 0, 1)]
    assert trap_rainwater([0, 1, 0, 2, 1, 0, 1, 3, 2, 1, 2, 1]) == 6


def test_sliding_window_suite() -> None:
    assert max_sum_fixed_window([2, 1, 5, 1, 3, 2], 3) == 9.0
    assert longest_unique_substring("abcabcbb") == 3
    assert min_window_substring("ADOBECODEBANC", "ABC") == "BANC"
    assert min_window_substring("abc", "z") == ""


def test_kadane_subarray_linear_and_circular() -> None:
    total, lo, hi = kadane_max_subarray([-2, 1, -3, 4, -1, 2, 1, -5, 4])
    assert (total, lo, hi) == (6.0, 3, 7)
    assert kadane_circular_max([5, -3, 5]) == 10.0
    assert kadane_circular_max([-8, -3, -6, -2]) == -2.0


def test_kmp_search_lps_and_overlaps() -> None:
    assert compute_lps("ababd") == [0, 0, 1, 2, 0]
    assert kmp_search("ababcabcabababd", "ababd") == [10]
    assert kmp_search("aaaaaa", "aaa") == [0, 1, 2, 3]


def test_rabin_karp_matches_exact() -> None:
    assert rabin_karp_search("abracadabra", "abra") == [0, 7]
    assert rabin_karp_search("aaaaaa", "aa") == [0, 1, 2, 3, 4]
    assert rabin_karp_search("hello", "world") == []


def test_z_algorithm_array_and_search() -> None:
    assert compute_z_array("aabxaabx") == [0, 1, 0, 0, 4, 1, 0, 0]
    assert z_search("aabxaabxcaabxaabxay", "aabx") == [0, 4, 9, 13]
    assert z_search("a\x00b\x00a\x00b", "a\x00b") == [0, 4]


def test_manacher_palindrome_even_odd_and_sentinel() -> None:
    assert longest_palindrome("babadada") == "adada"
    assert longest_palindrome("cbbd") == "bb"
    assert longest_palindrome("a#a#a") == "a#a#a"
    assert longest_palindrome("x") == "x"


def test_dag_longest_path_and_cycle_rejection() -> None:
    nodes = ["A", "B", "C", "D", "E", "F"]
    edges = [
        ("A", "B", 3.0),
        ("A", "C", 2.0),
        ("B", "D", 6.0),
        ("C", "D", 1.0),
        ("C", "E", 4.0),
        ("D", "F", 5.0),
        ("E", "F", 2.0),
    ]
    assert dag_longest_path(nodes, edges, source="A") == (14.0, ["A", "B", "D", "F"])
    with pytest.raises(ValueError):
        dag_longest_path(["A", "B"], [("A", "B", 1.0), ("B", "A", 1.0)])


def test_astar_pathfinding_grid() -> None:
    grid = [
        [0, 0, 0, 1, 0],
        [0, 1, 0, 1, 0],
        [0, 1, 0, 0, 0],
        [0, 0, 0, 1, 0],
    ]
    path, expanded = astar_grid(grid, (0, 0), (3, 4))
    assert path[0] == (0, 0) and path[-1] == (3, 4)
    assert len(path) - 1 == 7
    assert expanded > 0
    blocked = [[0, 1], [1, 0]]
    assert astar_grid(blocked, (0, 0), (1, 1))[0] == []


def test_floyd_warshall_paths_and_neg_cycle() -> None:
    edges = [(0, 1, 3.0), (0, 3, 7.0), (1, 2, 2.0), (2, 3, 1.0), (3, 0, 2.0)]
    dist, nxt = floyd_warshall(4, edges)
    assert dist[0][3] == 6.0
    assert reconstruct_fw_path(nxt, 0, 3) == [0, 1, 2, 3]
    with pytest.raises(ValueError):
        floyd_warshall(2, [(0, 1, -2.0), (1, 0, -1.0)])


def test_prim_mst_cost_and_disconnected() -> None:
    nodes = ["A", "B", "C", "D", "E"]
    edges = [
        ("A", "B", 2.0),
        ("A", "C", 3.0),
        ("B", "C", 1.0),
        ("B", "D", 4.0),
        ("C", "D", 5.0),
        ("C", "E", 6.0),
        ("D", "E", 7.0),
    ]
    cost, mst = prim_mst(nodes, edges, "A")
    assert cost == 13.0
    assert len(mst) == 4
    with pytest.raises(ValueError):
        prim_mst(["A", "B", "C"], [("A", "B", 1.0)])


def test_tarjan_scc_partition() -> None:
    nodes = ["a", "b", "c", "d", "e", "f", "g", "h"]
    edges = [
        ("a", "b"),
        ("b", "c"),
        ("b", "e"),
        ("b", "f"),
        ("c", "d"),
        ("c", "g"),
        ("d", "c"),
        ("d", "h"),
        ("e", "a"),
        ("e", "f"),
        ("f", "g"),
        ("g", "f"),
        ("h", "d"),
        ("h", "g"),
    ]
    sccs = sorted(tarjan_scc(nodes, edges))
    assert sccs == [["a", "b", "e"], ["c", "d", "h"], ["f", "g"]]


def test_bridges_articulation_points() -> None:
    edges = [(0, 1), (1, 2), (2, 0), (2, 3), (3, 4), (4, 5), (5, 3), (5, 6)]
    bridges, arts = find_bridges_and_articulation(7, edges)
    assert bridges == [(2, 3), (5, 6)]
    assert arts == [2, 3, 5]


def test_quickselect_matches_sorted_and_median() -> None:
    vals = [rng_v for rng_v in [random.Random(21).randint(-20, 20) for _ in range(100)]]
    expected = sorted(vals)
    for k in (0, 17, 50, 99):
        assert quickselect(vals, k, seed=3) == expected[k]
    assert median(vals, seed=3) == 0.5 * (expected[49] + expected[50])


def test_linear_sorts_match_builtin() -> None:
    ints = [random.Random(7).randint(-1000, 1000) for _ in range(150)]
    floats = [random.Random(8).random() * 100 - 50 for _ in range(150)]
    assert counting_sort(ints) == sorted(ints)
    assert radix_sort(ints) == sorted(ints)
    assert bucket_sort(floats) == sorted(floats)


def test_coin_change_dp_and_unbounded_knapsack() -> None:
    assert min_coins([1, 3, 4], 6) == (2, [3, 3])
    assert min_coins([2], 3) == (-1, [])
    assert count_coin_combinations([1, 2, 5], 5) == 4
    assert unbounded_knapsack([2, 3, 5], [10, 14, 30], 11) == 60


def test_matrix_chain_dp_clrs_instance() -> None:
    ops, expr = matrix_chain_order([30, 35, 15, 5, 10, 20, 25])
    assert ops == 15125
    assert expr == "((A1(A2A3))((A4A5)A6))"


def test_lis_patience_strictly_increasing() -> None:
    seq = [10, 9, 2, 5, 3, 7, 101, 18]
    lis = longest_increasing_subsequence(seq)
    assert len(lis) == 4
    assert lis_length(seq) == 4
    assert all(a < b for a, b in itertools.pairwise(lis))


def test_edit_distance_ops_replay() -> None:
    dist, ops = edit_distance_with_ops("kitten", "sitting")
    assert dist == 3
    assert apply_ops(ops) == "sitting"
    assert sum(1 for kind, _, _ in ops if kind != "match") == 3


def test_weighted_intervals_dp_optimum() -> None:
    jobs = [(1, 3, 5), (2, 5, 6), (4, 6, 5), (6, 7, 4), (5, 8, 11), (7, 9, 2)]
    val, chosen = weighted_interval_schedule(jobs)
    assert val == 17.0
    assert sum(j[2] for j in chosen) == 17.0
    for a, b in itertools.pairwise(chosen):
        assert a[1] <= b[0]


def test_job_sequencing_deadlines_profit() -> None:
    jobs = [("J1", 2, 100), ("J2", 1, 19), ("J3", 2, 27), ("J4", 1, 25), ("J5", 3, 15)]
    profit, sched = schedule_jobs_deadlines(jobs)
    assert profit == 142.0
    assert [jid for _, jid in sched] == ["J3", "J1", "J5"]


def test_convex_hull_square_and_area() -> None:
    pts = [(0, 0), (2, 0), (2, 2), (0, 2), (1, 1), (1, 0), (0, 1)]
    hull = convex_hull(pts)
    assert hull == [(0, 0), (2, 0), (2, 2), (0, 2)]
    assert polygon_area(hull) == 4.0


def test_sweep_line_intervals_merge_and_peak() -> None:
    ivs = [(1, 4), (2, 5), (3, 6), (6, 8), (7, 9)]
    assert merge_intervals(ivs) == [(1, 9)]
    assert total_coverage(ivs) == 8.0
    assert peak_overlap(ivs) == 3


def test_binary_search_answer_split_and_shipping() -> None:
    assert split_array_min_max_sum([7, 2, 5, 10, 8], 2) == 18
    assert min_shipping_capacity([1, 2, 3, 4, 5, 6, 7, 8, 9, 10], 5) == 15


def test_reservoir_sampling_and_shuffle() -> None:
    src = list(range(20))
    shuf = fisher_yates_shuffle(src, seed=12)
    assert sorted(shuf) == src
    assert shuf != src
    sample = reservoir_sample(range(500), 15, seed=12)
    assert len(sample) == 15
    assert len(set(sample)) == 15
    assert all(0 <= x < 500 for x in sample)
