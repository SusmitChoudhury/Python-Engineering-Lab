"""Unit tests for all Algorithms experiments (AL-001 through AL-006)."""

from __future__ import annotations

import random

import pytest

from experiments.algorithms.dynamic_programming import (
    edit_distance,
    knapsack_01,
    longest_common_subsequence,
)
from experiments.algorithms.graph_algorithms import (
    bellman_ford,
    dijkstra,
    kruskal_mst,
    reconstruct_path,
)
from experiments.algorithms.greedy import (
    fractional_knapsack,
    huffman_decode,
    huffman_encode,
    select_max_intervals,
)
from experiments.algorithms.recursion import (
    count_n_queens,
    fast_pow,
    fibonacci_memo,
    flatten_dict,
)
from experiments.algorithms.searching import (
    binary_search,
    exponential_search,
    jump_search,
    linear_search,
    lower_bound,
)
from experiments.algorithms.sorting import (
    heapsort,
    insertion_sort,
    merge_sort,
    quicksort_3way,
)


def test_search_algorithms_agree_on_present_and_absent() -> None:
    arr = list(range(0, 1000, 3))
    for target in (0, 300, 999, 500):
        expected = arr.index(target) if target in arr else -1
        assert linear_search(arr, target) == expected
        assert binary_search(arr, target) == expected
        assert jump_search(arr, target) == expected
        assert exponential_search(arr, target) == expected
    assert lower_bound([1, 3, 5, 7], 4) == 2


def test_sorting_algorithms_match_builtin() -> None:
    rng = random.Random(10)
    samples = [
        [],
        [1],
        [5, 4, 3, 2, 1],
        [3, 3, 1, 2, 3, 1, 2, 2],
        [rng.randint(-50, 50) for _ in range(120)],
    ]
    for data in samples:
        expected = sorted(data)
        assert insertion_sort(data) == expected
        assert merge_sort(data) == expected
        assert quicksort_3way(data, seed=5) == expected
        assert heapsort(data) == expected


def test_recursion_solvers() -> None:
    assert count_n_queens(4) == 2
    assert count_n_queens(8) == 92
    assert fast_pow(3, 19, 1_000_000_007) == pow(3, 19, 1_000_000_007)
    assert fibonacci_memo(10) == 55
    assert flatten_dict({"a": {"b": 1, "c": {"d": 2}}}) == {"a.b": 1, "a.c.d": 2}


def test_dynamic_programming_solvers() -> None:
    val, chosen = knapsack_01([2, 3, 4, 5], [3, 4, 5, 6], capacity=5)
    assert val == 7
    assert sum([2, 3, 4, 5][i] for i in chosen) <= 5
    assert len(longest_common_subsequence("ABCBDAB", "BDCABA")) == 4
    assert edit_distance("kitten", "sitting") == 3
    assert edit_distance("same", "same") == 0


def test_greedy_solvers_and_huffman_roundtrip() -> None:
    selected = select_max_intervals([(0, 6), (1, 4), (3, 5), (5, 7), (8, 11)])
    assert len(selected) == 3
    assert fractional_knapsack([10, 20, 30], [60, 100, 120], 50) == 240.0
    text = "autonomous python engineering benchmark report"
    encoded, codes = huffman_encode(text)
    assert huffman_decode(encoded, codes) == text
    assert len(encoded) < len(text) * 8


def test_graph_shortest_paths_and_mst() -> None:
    adj = {
        "A": [("B", 2), ("C", 5)],
        "B": [("C", 1), ("D", 4)],
        "C": [("D", 1)],
        "D": [],
    }
    dist, prev = dijkstra(adj, "A")
    assert dist["D"] == 4.0
    assert reconstruct_path(prev, "D") == ["A", "B", "C", "D"]
    edges = [(u, v, float(w)) for u, nbrs in adj.items() for v, w in nbrs]
    assert bellman_ford(list(adj), edges, "A") == dist
    mst_cost, mst_edges = kruskal_mst(list(adj), edges)
    assert mst_cost == 4.0
    assert len(mst_edges) == 3

    with pytest.raises(ValueError):
        bellman_ford(["X", "Y"], [("X", "Y", -2.0), ("Y", "X", -1.0)], "X")
