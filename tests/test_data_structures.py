"""Unit tests for all Data Structures experiments (DS-001 through DS-007)."""

from __future__ import annotations

import pytest

from experiments.data_structures.bst import BinarySearchTree
from experiments.data_structures.graph import Graph
from experiments.data_structures.hash_table import HashTable
from experiments.data_structures.heap import MinHeap, top_k_largest
from experiments.data_structures.linked_list import DoublyLinkedList
from experiments.data_structures.queue_impl import CircularQueue
from experiments.data_structures.stack import MinStack, Stack, is_balanced_delimiters


def test_stack_lifo_and_capacity() -> None:
    s: Stack[int] = Stack(max_capacity=2)
    s.push(1)
    s.push(2)
    assert s.peek() == 2
    assert list(s) == [2, 1]
    with pytest.raises(OverflowError):
        s.push(3)
    assert s.pop() == 2
    assert s.pop() == 1
    with pytest.raises(IndexError):
        s.pop()


def test_stack_min_tracking_and_brackets() -> None:
    ms = MinStack()
    for val in [5, 2, 2, 4, 1, 1, 3]:
        ms.push(val)
    assert ms.get_min() == 1
    assert ms.min_tracker_entries == 3
    ms.pop()
    ms.pop()
    assert ms.get_min() == 1
    ms.pop()
    assert ms.get_min() == 2
    assert is_balanced_delimiters("{[()()]}") is True
    assert is_balanced_delimiters("([)]") is False
    assert is_balanced_delimiters("(((") is False


def test_queue_circular_wrap_and_growth() -> None:
    q: CircularQueue[int] = CircularQueue(capacity=3, auto_grow=True)
    q.enqueue(10)
    q.enqueue(20)
    assert q.dequeue() == 10
    q.enqueue(30)
    q.enqueue(40)
    q.enqueue(50)  # triggers resize while wrapped
    assert q.capacity == 6
    assert [q.dequeue() for _ in range(4)] == [20, 30, 40, 50]
    assert len(q) == 0


def test_queue_fixed_overflow() -> None:
    q: CircularQueue[int] = CircularQueue(capacity=2, auto_grow=False)
    q.enqueue(1)
    q.enqueue(2)
    with pytest.raises(OverflowError):
        q.enqueue(3)


def test_linked_list_operations_and_reverse() -> None:
    dll = DoublyLinkedList([10, 20, 30])
    dll.prepend(5)
    node = dll.find(20)
    assert node is not None
    assert dll.unlink(node) == 20
    assert list(dll) == [5, 10, 30]
    dll.reverse()
    assert list(dll) == [30, 10, 5]
    assert dll.pop_front() == 30
    assert dll.pop_back() == 5
    assert list(dll) == [10]


def test_bst_insert_delete_range_and_validity() -> None:
    bst = BinarySearchTree([50, 30, 70, 20, 40, 60, 80])
    assert bst.inorder() == [20, 30, 40, 50, 60, 70, 80]
    assert bst.range_query(25, 65) == [30, 40, 50, 60]
    assert bst.search(40) is not None
    assert bst.delete(30) is True
    assert bst.delete(999) is False
    assert bst.is_valid() is True
    assert bst.inorder() == [20, 40, 50, 60, 70, 80]
    assert len(bst) == 6


def test_heap_floyd_and_top_k() -> None:
    data = [19, 3, 42, 7, 88, 12, 55, 1, 91]
    h = MinHeap(data)
    assert h.is_valid_heap() is True
    assert [h.pop() for _ in range(len(h))] == sorted(data)
    assert top_k_largest(data, 3) == [91, 88, 55]
    assert top_k_largest(data, 0) == []


def test_hash_table_collisions_tombstones_and_resize() -> None:
    ht = HashTable(initial_capacity=8)
    for i in range(150):
        ht[f"k{i}"] = i
    for i in range(0, 150, 2):
        del ht[f"k{i}"]
    assert len(ht) == 75
    assert ht.load_factor <= ht.MAX_LOAD_FACTOR + 0.05
    assert "k1" in ht
    assert "k2" not in ht
    assert ht["k149"] == 149
    with pytest.raises(KeyError):
        _ = ht["missing"]


def test_graph_traversals_topo_and_cycles() -> None:
    g = Graph(directed=True)
    g.add_edge("a", "b")
    g.add_edge("a", "c")
    g.add_edge("b", "d")
    g.add_edge("c", "d")
    assert g.has_cycle() is False
    topo = g.topological_sort()
    assert topo.index("a") < topo.index("b") < topo.index("d")
    assert set(g.bfs("a")) == {"a", "b", "c", "d"}
    assert set(g.dfs("a")) == {"a", "b", "c", "d"}

    g.add_edge("d", "a")
    assert g.has_cycle() is True
    with pytest.raises(ValueError):
        g.topological_sort()
