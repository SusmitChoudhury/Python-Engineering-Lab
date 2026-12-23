"""Unit tests for extended Data Structures experiments (DS-008 through DS-031)."""

from __future__ import annotations

import ast
import importlib
import pathlib
import random

import pytest
from experiments.data_structures.adj_matrix_graph import AdjMatrixGraph
from experiments.data_structures.avl_tree import AVLTree
from experiments.data_structures.bloom_filter import BloomFilter
from experiments.data_structures.btree import BTree
from experiments.data_structures.byte_ring_buffer import ByteRingBuffer
from experiments.data_structures.count_min_sketch import CountMinSketch
from experiments.data_structures.deque_impl import Deque
from experiments.data_structures.disjoint_set import DisjointSet
from experiments.data_structures.fenwick_tree import FenwickTree
from experiments.data_structures.hyperloglog import HyperLogLog
from experiments.data_structures.indexed_priority_queue import IndexedPriorityQueue
from experiments.data_structures.interval_tree import IntervalTree
from experiments.data_structures.lfu_cache import LFUCache
from experiments.data_structures.lru_cache import LRUCache
from experiments.data_structures.monotonic_queue import MonotonicQueue, sliding_window_extrema
from experiments.data_structures.monotonic_stack import (
    largest_histogram_area,
    next_greater_elements,
    stock_span,
)
from experiments.data_structures.radix_tree import RadixTree
from experiments.data_structures.rope import Rope
from experiments.data_structures.segment_tree import SegmentTree
from experiments.data_structures.skip_list import SkipList
from experiments.data_structures.sparse_matrix_csr import CSRMatrix
from experiments.data_structures.suffix_array import SuffixArrayIndex
from experiments.data_structures.treap import Treap
from experiments.data_structures.trie import Trie

DS_MODULES = [
    ("trie", "DS-008"),
    ("avl_tree", "DS-009"),
    ("segment_tree", "DS-010"),
    ("fenwick_tree", "DS-011"),
    ("disjoint_set", "DS-012"),
    ("lru_cache", "DS-013"),
    ("lfu_cache", "DS-014"),
    ("skip_list", "DS-015"),
    ("bloom_filter", "DS-016"),
    ("deque_impl", "DS-017"),
    ("indexed_priority_queue", "DS-018"),
    ("adj_matrix_graph", "DS-019"),
    ("sparse_matrix_csr", "DS-020"),
    ("byte_ring_buffer", "DS-021"),
    ("btree", "DS-022"),
    ("radix_tree", "DS-023"),
    ("rope", "DS-024"),
    ("treap", "DS-025"),
    ("suffix_array", "DS-026"),
    ("interval_tree", "DS-027"),
    ("monotonic_queue", "DS-028"),
    ("monotonic_stack", "DS-029"),
    ("count_min_sketch", "DS-030"),
    ("hyperloglog", "DS-031"),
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

DS_DIR = pathlib.Path("experiments/data_structures")


def _extract_meta_literal(path: pathlib.Path) -> dict:
    tree = ast.parse(path.read_text(encoding="utf-8"))
    for node in tree.body:
        if isinstance(node, ast.Assign):
            for target in node.targets:
                if isinstance(target, ast.Name) and target.id == "EXPERIMENT_META":
                    return ast.literal_eval(node.value)
    raise AssertionError(f"EXPERIMENT_META not found in {path}")


@pytest.mark.parametrize(("stem", "task_id"), DS_MODULES)
def test_ds_meta_and_run_experiment(stem: str, task_id: str) -> None:
    meta = _extract_meta_literal(DS_DIR / f"{stem}.py")
    assert set(meta.keys()) == REQUIRED_META_KEYS
    assert meta["id"] == task_id
    assert meta["category"] == "data_structures"
    mod = importlib.import_module(f"experiments.data_structures.{stem}")
    res = mod.run_experiment()
    assert res["status"] == "ok"
    assert res["task_id"] == task_id
    assert res["title"] == meta["title"]


def test_trie_insert_search_autocomplete_delete() -> None:
    t = Trie()
    for w in ["car", "card", "care", "cart", "dog"]:
        t.insert(w)
    t.insert("car")  # duplicate ignored
    assert len(t) == 5
    assert t.search("card") is True
    assert t.search("ca") is False
    assert t.starts_with("car") is True
    assert t.count_prefix("car") == 4
    assert t.autocomplete("car", limit=3) == ["car", "card", "care"]
    assert t.delete("card") is True
    assert t.delete("missing") is False
    assert t.search("card") is False
    assert t.search("car") is True
    assert t.count_prefix("car") == 3


def test_avl_tree_balance_and_deletion() -> None:
    tree = AVLTree(range(1, 50))
    assert tree.is_balanced() is True
    assert tree.height() <= 7
    assert tree.contains(25) is True
    assert tree.contains(99) is False
    for k in [1, 25, 49, 10, 30, 11, 12]:
        assert tree.delete(k) is True
    assert tree.delete(999) is False
    assert tree.is_balanced() is True
    assert tree.inorder() == sorted(set(range(1, 50)) - {1, 25, 49, 10, 30, 11, 12})


def test_segment_tree_sum_and_min() -> None:
    vals = [5, 2, 6, 3, 1, 7, 4, 8]
    st = SegmentTree(vals)
    for lo in range(len(vals)):
        for hi in range(lo + 1, len(vals) + 1):
            assert st.query_sum(lo, hi) == sum(vals[lo:hi])
            assert st.query_min(lo, hi) == min(vals[lo:hi])
    st.update(4, 10)
    assert st.query_sum(1, 5) == 21.0
    assert st.query_min(1, 5) == 2.0
    with pytest.raises(ValueError):
        st.query_min(2, 2)


def test_fenwick_tree_prefix_and_range() -> None:
    vals = [3, 2, -1, 6, 5, 4, -3, 3]
    ft = FenwickTree(vals)
    assert ft.range_sum(2, 6) == 14.0
    ft.add(3, 4)
    vals[3] += 4
    for r in range(len(vals) + 1):
        assert ft.prefix_sum(r) == sum(vals[:r])
    assert ft.range_sum(2, 6) == 18.0


def test_disjoint_set_union_find() -> None:
    dsu = DisjointSet(6)
    assert dsu.components == 6
    assert dsu.union(0, 1) is True
    assert dsu.union(1, 2) is True
    assert dsu.union(0, 2) is False
    assert dsu.union(3, 4) is True
    assert dsu.connected(0, 2) is True
    assert dsu.connected(0, 3) is False
    assert dsu.component_size(1) == 3
    assert dsu.components == 3


def test_lru_cache_eviction_and_update() -> None:
    cache: LRUCache[str, int] = LRUCache(3)
    cache.put("a", 1)
    cache.put("b", 2)
    cache.put("c", 3)
    assert cache.get("a") == 1
    cache.put("d", 4)
    assert cache.get("b") is None
    assert cache.keys_mru() == ["d", "a", "c"]
    cache.put("c", 30)
    assert cache.get("c") == 30
    assert cache.evictions == 1


def test_lfu_cache_frequency_and_tie_break() -> None:
    cache: LFUCache[int, int] = LFUCache(2)
    cache.put(1, 10)
    cache.put(2, 20)
    assert cache.get(1) == 10
    cache.put(3, 30)  # evicts 2 (freq 1)
    assert cache.get(2) is None
    assert cache.get(3) == 30  # freq 2; key 1 also freq 2, older
    cache.put(4, 40)  # evicts 1 (LRU among freq 2)
    assert cache.get(1) is None
    assert cache.get(3) == 30
    assert cache.get(4) == 40


def test_skip_list_crud_and_range() -> None:
    sl = SkipList(seed=11)
    nums = random.Random(5).sample(range(200), 60)
    for x in nums:
        sl.insert(x)
    assert len(sl) == 60
    for x in nums[:15]:
        assert sl.delete(x) is True
    assert sl.delete(999) is False
    remaining = sorted(nums[15:])
    assert sl.range_query(0, 200) == remaining
    assert sl.contains(nums[20]) is True
    assert sl.contains(nums[0]) is False


def test_bloom_filter_zero_false_negatives() -> None:
    bf = BloomFilter(expected_items=300, fp_rate=0.01)
    for i in range(300):
        bf.add(f"k-{i}")
    assert all(f"k-{i}" in bf for i in range(300))
    fps = sum(1 for i in range(1000) if f"miss-{i}" in bf)
    assert fps < 50


def test_deque_impl_ends_and_rotate() -> None:
    dq: Deque[int] = Deque([1, 2, 3])
    dq.push_front(0)
    dq.push_back(4)
    assert dq.peek_front() == 0
    assert dq.peek_back() == 4
    dq.rotate(2)
    assert list(dq) == [3, 4, 0, 1, 2]
    assert dq.pop_front() == 3
    assert dq.pop_back() == 2
    assert len(dq) == 3


def test_indexed_priority_queue_decrease_and_remove() -> None:
    ipq: IndexedPriorityQueue[str] = IndexedPriorityQueue()
    ipq.push("a", 5)
    ipq.push("b", 3)
    ipq.push("c", 8)
    ipq.decrease_key("c", 1)
    assert "b" in ipq
    ipq.remove("b")
    assert "b" not in ipq
    assert ipq.pop_min() == ("c", 1.0)
    assert ipq.pop_min() == ("a", 5.0)
    with pytest.raises(IndexError):
        ipq.pop_min()


def test_adj_matrix_graph_ops_and_walks() -> None:
    g = AdjMatrixGraph(4, directed=True)
    g.add_edge(0, 1, 2)
    g.add_edge(1, 2, 3)
    g.add_edge(0, 2, 5)
    g.add_edge(2, 3, 1)
    assert g.has_edge(1, 2) is True
    assert g.weight(1, 2) == 3.0
    assert g.degree(0) == 2
    assert g.edge_count() == 4
    assert g.walks_of_length_2()[0][3] == 1
    g.remove_edge(0, 2)
    assert g.has_edge(0, 2) is False


def test_sparse_matrix_csr_roundtrip_and_matvec() -> None:
    dense = [[1, 0, 2], [0, 0, 0], [3, 4, 0]]
    csr = CSRMatrix.from_dense(dense)
    assert csr.nnz == 4
    assert csr.to_dense() == [[float(x) for x in row] for row in dense]
    assert csr.get(2, 1) == 4.0
    assert csr.get(1, 2) == 0.0
    assert csr.matvec([2, 3, 4]) == [10.0, 0.0, 18.0]


def test_byte_ring_buffer_wrap_and_bounds() -> None:
    rb = ByteRingBuffer(6)
    rb.write(b"abcd")
    assert rb.read(2) == b"ab"
    rb.write(b"efgh")
    assert rb.peek(3) == b"cde"
    assert rb.read() == b"cdefgh"
    assert len(rb) == 0
    with pytest.raises(BufferError):
        rb.write(b"1234567")


def test_btree_split_search_uniform_leaves() -> None:
    keys = random.Random(3).sample(range(200), 80)
    bt = BTree(min_degree=2, items=keys)
    assert len(bt) == 80
    assert bt.inorder() == sorted(keys)
    assert bt.leaf_depths_uniform() is True
    assert bt.search(keys[0]) is True
    assert bt.search(999) is False


def test_radix_tree_compression_and_prefix() -> None:
    words = ["romane", "romanus", "romulus", "rubens", "ruber"]
    rt = RadixTree()
    for w in words:
        rt.insert(w)
    assert len(rt) == 5
    assert rt.node_count() < sum(len(w) for w in words)
    assert rt.search("romanus") is True
    assert rt.search("roman") is False
    assert rt.prefix_search("rom") == ["romane", "romanus", "romulus"]
    assert rt.prefix_search("xyz") == []


def test_rope_concat_split_insert_slice() -> None:
    r = Rope("hello ").concat("world!")
    r2 = r.insert(6, "pythonic ")
    assert r2.to_str() == "hello pythonic world!"
    assert r2.char_at(6) == "p"
    assert r2.slice(6, 14) == "pythonic"
    assert r2.rebalance().to_str() == r2.to_str()


def test_treap_invariants_and_delete() -> None:
    tr = Treap(range(50), seed=99)
    assert tr.is_valid() is True
    assert tr.inorder() == list(range(50))
    for k in range(0, 50, 3):
        assert tr.delete(k) is True
    assert tr.delete(500) is False
    assert tr.is_valid() is True
    assert tr.inorder() == [k for k in range(50) if k % 3 != 0]


def test_suffix_array_lcp_and_search() -> None:
    idx = SuffixArrayIndex("banana")
    assert idx.sa == [5, 3, 1, 0, 4, 2]
    assert idx.search("ana") == [1, 3]
    assert idx.search("xyz") == []
    assert idx.longest_repeated_substring() == "ana"


def test_interval_tree_overlap_and_point() -> None:
    tree = IntervalTree()
    for lo, hi, lbl in [(15, 20, "a"), (10, 30, "b"), (17, 19, "c"), (5, 20, "d"), (30, 40, "e")]:
        tree.insert(lo, hi, lbl)
    assert [lbl for _, _, lbl in tree.query_overlap(14, 16)] == ["d", "b", "a"]
    assert [lbl for _, _, lbl in tree.query_point(30)] == ["b", "e"]
    assert tree.query_overlap(50, 60) == []


def test_monotonic_queue_sliding_extrema() -> None:
    vals = [1, 3, -1, -3, 5, 3, 6, 7]
    assert sliding_window_extrema(vals, 3, mode="max") == [3, 3, 5, 5, 6, 7]
    assert sliding_window_extrema(vals, 3, mode="min") == [-1, -3, -3, -3, 3, 3]
    mq = MonotonicQueue("max")
    mq.push(4)
    mq.push(2)
    mq.expire_before(1)
    assert mq.extremum() == 2


def test_monotonic_stack_algorithms() -> None:
    assert next_greater_elements([2, 1, 5, 6, 2, 3]) == [2, 2, 3, -1, 5, -1]
    assert stock_span([100, 80, 60, 70, 60, 75, 85]) == [1, 1, 1, 2, 1, 4, 6]
    assert largest_histogram_area([2, 1, 5, 6, 2, 3]) == 10
    assert largest_histogram_area([4, 4, 4]) == 12


def test_count_min_sketch_bounds_and_merge() -> None:
    a = CountMinSketch.from_error_bounds(epsilon=0.01, delta=0.01)
    b = CountMinSketch.from_error_bounds(epsilon=0.01, delta=0.01)
    a.add("alpha", 120)
    b.add("alpha", 80)
    merged = a.merge(b)
    assert merged.estimate("alpha") >= 200
    assert merged.estimate("alpha") <= 210


def test_hyperloglog_accuracy_and_merge() -> None:
    h1 = HyperLogLog(precision=10)
    h2 = HyperLogLog(precision=10)
    for i in range(2000):
        h1.add(f"u:{i}")
    for i in range(1000, 3000):
        h2.add(f"u:{i}")
    merged = h1.merge(h2)
    est = merged.count()
    assert 2400 <= est <= 3600
