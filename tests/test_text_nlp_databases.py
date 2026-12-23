"""Unit tests for Text, NLP & Storage Engines experiments (TN-001 through TN-031)."""

from __future__ import annotations

import importlib

import pytest
from experiments.text_nlp_databases.bm25_ranking import BM25Index
from experiments.text_nlp_databases.bplustree_index import BPlusTree
from experiments.text_nlp_databases.buffer_pool_lru import BufferPoolManager
from experiments.text_nlp_databases.bwt_transform import bwt_decode, bwt_encode
from experiments.text_nlp_databases.join_algorithms import hash_join, nested_loop_join
from experiments.text_nlp_databases.log_compaction import TOMBSTONE, compact_segments
from experiments.text_nlp_databases.lzw_compression import lzw_decode, lzw_encode
from experiments.text_nlp_databases.markdown_toc import extract_toc
from experiments.text_nlp_databases.postings_compression import (
    compress_postings,
    decompress_postings,
)
from experiments.text_nlp_databases.sql_mini_executor import execute_select
from experiments.text_nlp_databases.trigram_search import TrigramIndex

TN_MODULES: list[tuple[str, str]] = [
    ("tokenizer_pipeline", "TN-001"),
    ("ngram_language_model", "TN-002"),
    ("tfidf_search", "TN-003"),
    ("bm25_ranking", "TN-004"),
    ("inverted_index", "TN-005"),
    ("spell_checker", "TN-006"),
    ("phonetic_codes", "TN-007"),
    ("suffix_stemmer", "TN-008"),
    ("keyword_extractor", "TN-009"),
    ("sentence_segmenter", "TN-010"),
    ("extractive_summary", "TN-011"),
    ("sentiment_lexicon", "TN-012"),
    ("cosine_dedup", "TN-013"),
    ("minhash_jaccard", "TN-014"),
    ("simhash_fingerprint", "TN-015"),
    ("varint_codec", "TN-016"),
    ("rle_delta_codec", "TN-017"),
    ("bwt_transform", "TN-018"),
    ("mtf_transform", "TN-019"),
    ("lzw_compression", "TN-020"),
    ("sql_mini_parser", "TN-021"),
    ("sql_mini_executor", "TN-022"),
    ("join_algorithms", "TN-023"),
    ("query_cost_estimator", "TN-024"),
    ("bplustree_index", "TN-025"),
    ("buffer_pool_lru", "TN-026"),
    ("postings_compression", "TN-027"),
    ("log_compaction", "TN-028"),
    ("trigram_search", "TN-029"),
    ("markdown_toc", "TN-030"),
    ("diff_hunk_formatter", "TN-031"),
]


@pytest.mark.parametrize("stem,tid", TN_MODULES, ids=[s for s, _ in TN_MODULES])
def test_text_nlp_databases_experiment_runs(stem: str, tid: str) -> None:
    mod = importlib.import_module(f"experiments.text_nlp_databases.{stem}")
    res = mod.run_experiment()
    assert res["status"] == "ok"
    assert res["task_id"] == tid
    assert res["metrics"]
    assert res["observations"]
    assert res["limitations"]


def test_nlp_compression_and_storage_engines() -> None:
    bm25 = BM25Index({"d0": "python search engine", "d1": "sorting algorithms guide", "d2": "python data lab"})
    hits = bm25.score("python search")
    assert hits[0][0] == "d0"

    bwt, idx = bwt_encode("banana")
    assert bwt_decode(bwt, idx) == "banana"

    text = b"ABABABAABABABA"
    assert lzw_decode(lzw_encode(text)) == text

    docs = [10, 25, 100, 101, 500]
    assert decompress_postings(compress_postings(docs)) == docs

    tree = BPlusTree(max_keys=4)
    for i in range(1, 20):
        tree.insert(i, i * 10)
    assert tree.search(14) == 140
    assert [k for k, _ in tree.range_scan(5, 9)] == [5, 6, 7, 8, 9]

    pool = BufferPoolManager(capacity=2, disk={1: "a", 2: "b", 3: "c"})
    pool.fetch_page(1)  # pinned
    pool.fetch_page(2)
    pool.unpin_page(2, is_dirty=True, new_data="b2")
    pool.fetch_page(3)  # evicts 2 & flushes
    assert pool.disk[2] == "b2"

    assert compact_segments([[("a", "1"), ("b", "1")], [("b", TOMBSTONE)]]) == [("a", "1")]

    rows = execute_select(
        {"t": [{"id": 1, "v": 10}, {"id": 2, "v": 50}]},
        "SELECT id FROM t WHERE v >= 20",
    )
    assert rows == [{"id": 2}]

    l_rows = [{"k": 1, "a": 10}, {"k": 2, "a": 20}]
    r_rows = [{"k": 1, "b": "x"}]
    assert nested_loop_join(l_rows, r_rows, left_key="k", right_key="k")[0] == hash_join(l_rows, r_rows, left_key="k", right_key="k")[0]

    assert TrigramIndex(["python", "rust"]).search("pythn")[0][0] == "python"
    toc = extract_toc("# Title\n```sh\n# ignore\n```\n## Title\n")
    assert [h["slug"] for h in toc] == ["title", "title-1"]
