"""Unit tests for extended Python Internals experiments (PI-009 through PI-031)."""

from __future__ import annotations

import ast
import asyncio
import gc
import importlib
from array import array
from pathlib import Path

import pytest
from experiments.python_internals import (
    ast_analysis,
    asyncio_taskgroup,
    attribute_lookup,
    bisect_sorted,
    cached_property_lab,
    chainmap_userdict,
    contextvars_lab,
    dataclasses_comparison,
    descriptors,
    exception_groups,
    functools_dispatch,
    gc_generations,
    importlib_dynamic,
    inspect_signatures,
    itertools_combinators,
    memoryview_buffer,
    metaclasses_hooks,
    object_creation,
    operator_overloading,
    pattern_matching,
    struct_binary,
    warnings_deprecation,
    weakref_cache,
)

META_KEYS = {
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

PI_MODULES = [
    ("descriptors", "PI-009"),
    ("metaclasses_hooks", "PI-010"),
    ("attribute_lookup", "PI-011"),
    ("operator_overloading", "PI-012"),
    ("pattern_matching", "PI-013"),
    ("dataclasses_comparison", "PI-014"),
    ("functools_dispatch", "PI-015"),
    ("itertools_combinators", "PI-016"),
    ("cached_property_lab", "PI-017"),
    ("object_creation", "PI-018"),
    ("importlib_dynamic", "PI-019"),
    ("inspect_signatures", "PI-020"),
    ("ast_analysis", "PI-021"),
    ("chainmap_userdict", "PI-022"),
    ("weakref_cache", "PI-023"),
    ("contextvars_lab", "PI-024"),
    ("asyncio_taskgroup", "PI-025"),
    ("memoryview_buffer", "PI-026"),
    ("struct_binary", "PI-027"),
    ("bisect_sorted", "PI-028"),
    ("exception_groups", "PI-029"),
    ("warnings_deprecation", "PI-030"),
    ("gc_generations", "PI-031"),
]


@pytest.mark.parametrize(("stem", "task_id"), PI_MODULES)
def test_python_internals_ext_meta_and_runner(stem: str, task_id: str) -> None:
    path = Path("experiments/python_internals") / f"{stem}.py"
    tree = ast.parse(path.read_text(encoding="utf-8"))
    meta_literal = None
    for node in tree.body:
        if isinstance(node, ast.Assign) and any(
            isinstance(t, ast.Name) and t.id == "EXPERIMENT_META" for t in node.targets
        ):
            meta_literal = ast.literal_eval(node.value)
    assert isinstance(meta_literal, dict)
    assert set(meta_literal) == META_KEYS
    assert meta_literal["id"] == task_id
    assert meta_literal["category"] == "python_internals"

    mod = importlib.import_module(f"experiments.python_internals.{stem}")
    result = mod.run_experiment()
    assert result["status"] == "ok"
    assert result["task_id"] == task_id
    assert result["title"] == meta_literal["title"]


def test_descriptors_validation_and_bounds() -> None:
    cfg = descriptors.ServiceConfig("api", 8080, 1.5)
    assert cfg.port == 8080
    assert isinstance(descriptors.ServiceConfig.port, descriptors.ValidatedField)
    with pytest.raises(ValueError):
        cfg.port = 0
    with pytest.raises(ValueError):
        cfg.timeout = 500.0
    with pytest.raises(TypeError):
        cfg.port = True  # type: ignore[assignment]
    with pytest.raises(ValueError):
        cfg.name = "  "


def test_metaclasses_hooks_registry_and_contract() -> None:
    registry = metaclasses_hooks.build_demo_registry()
    assert set(registry) == {"upper", "reverse"}
    assert registry["upper"]().encode("ab") == "AB"
    with pytest.raises(TypeError):

        class MissingEncode(metaclass=metaclasses_hooks.ContractMeta):
            pass

        _ = MissingEncode


def test_attribute_lookup_trace_and_fallback() -> None:
    proxy = attribute_lookup.TracingProxy({"host": "db"}, defaults={"port": 5432})
    assert proxy.host == "db"
    assert proxy.port == 5432
    assert any(stage == "getattr_fallback" and name == "port" for stage, name in proxy.trace)
    assert not any(stage == "getattr_fallback" and name == "host" for stage, name in proxy.trace)
    with pytest.raises(AttributeError):
        _ = proxy.missing


def test_operator_overloading_vector_algebra() -> None:
    v1 = operator_overloading.Vector2D(3.0, 4.0)
    v2 = operator_overloading.Vector2D(1.0, -2.0)
    assert v1 + v2 == operator_overloading.Vector2D(4.0, 2.0)
    assert v1 - v2 == operator_overloading.Vector2D(2.0, 6.0)
    assert 2 * v1 == v1 * 2 == operator_overloading.Vector2D(6.0, 8.0)
    assert -v2 == operator_overloading.Vector2D(-1.0, 2.0)
    assert abs(v1) == pytest.approx(5.0)
    assert v1.dot(v2) == pytest.approx(-5.0)
    assert list(v1) == [3.0, 4.0]
    with pytest.raises(TypeError):
        _ = v1 + 1  # type: ignore[operator]


def test_pattern_matching_ast_and_commands() -> None:
    expr = pattern_matching.BinOp(
        "+",
        pattern_matching.Literal(2),
        pattern_matching.BinOp("*", pattern_matching.Literal(3), pattern_matching.Literal(5)),
    )
    assert pattern_matching.eval_expr(expr) == pytest.approx(17.0)
    with pytest.raises(ZeroDivisionError):
        pattern_matching.eval_expr(
            pattern_matching.BinOp("/", pattern_matching.Literal(1), pattern_matching.Literal(0))
        )
    assert pattern_matching.dispatch_command({"op": "sum", "values": [1, 2, 3]}) == 6
    assert pattern_matching.dispatch_command({"op": "scale", "values": [2, 3], "factor": 4}) == [8, 12]
    with pytest.raises(ValueError):
        pattern_matching.dispatch_command({"op": "rename", "from": "a", "to": "a"})


def test_dataclasses_comparison_properties() -> None:
    report = dataclasses_comparison.compare_record_types()
    assert report["asdict_equal_typeddict"] is True
    assert report["tuple_unpack_equal"] is True
    assert report["cross_eq_namedtuple_tuple"] is True
    assert report["has_dict"] == {"dataclass_slots": False, "namedtuple": False, "typeddict": False}


def test_functools_dispatch_and_pipeline() -> None:
    assert functools_dispatch.summarize(7) == "int:7"
    assert functools_dispatch.summarize("abc") == "str(len=3)"
    assert functools_dispatch.summarize([1, 2]) == "list(len=2)"
    assert functools_dispatch.summarize({"k": 1}) == "dict(keys=1)"
    assert functools_dispatch.summarize((1,)) == "other:tuple"
    out = functools_dispatch.apply_pipeline([1.0, 5.0], lambda xs: [x * 2 for x in xs], lambda xs: [x + 1 for x in xs])
    assert out == [3.0, 11.0]


def test_itertools_combinators_helpers() -> None:
    assert itertools_combinators.run_length_encode([1, 1, 2, 2, 2, 1]) == [(1, 2), (2, 3), (1, 1)]
    assert itertools_combinators.batch_stream([[1, 2], [3, 4, 5]], 2) == [(1, 2), (3, 4), (5,)]
    assert itertools_combinators.adjacent_deltas([1, 4, 4, 10]) == [3, 0, 6]
    assert itertools_combinators.take_window(range(10), 2, 5) == [2, 3, 4]
    with pytest.raises(ValueError):
        itertools_combinators.batch_stream([[1]], 0)


def test_cached_property_lab_memoizes_and_invalidates() -> None:
    series = cached_property_lab.StatisticalSeries([10.0, 20.0])
    first = series.summary
    assert series.summary is first
    assert series.compute_count == 1
    series.append(30.0)
    updated = series.summary
    assert updated["mean"] == pytest.approx(20.0)
    assert series.compute_count == 2


def test_object_creation_flyweight_identity_and_immutability() -> None:
    object_creation.InternedTag.reset_pool()
    a = object_creation.InternedTag("Cache")
    b = object_creation.InternedTag(" cache ")
    assert a is b
    assert object_creation.InternedTag.pool_stats()["reused"] == 1
    with pytest.raises(AttributeError):
        a.label = "other"
    with pytest.raises(ValueError):
        object_creation.InternedTag("   ")


def test_importlib_dynamic_loads_ephemeral_module(tmp_path: Path) -> None:
    plugin = tmp_path / "dyn_mod.py"
    plugin.write_text("VALUE = 21\ndef twice(x: int) -> int:\n    return x * 2\n", encoding="utf-8")
    mod, info = importlib_dynamic.load_module_from_path(plugin, "_test_dyn_mod", register=False)
    assert mod.twice(mod.VALUE) == 42
    assert info["origin"] == "dyn_mod.py"
    assert info["has_location"] is True


def test_inspect_signatures_binding_and_errors() -> None:
    bound = inspect_signatures.bind_and_validate(inspect_signatures.schedule_job, "sync", retries=5)
    assert bound == {"name": "sync", "retries": 5, "dry_run": False}
    with pytest.raises(TypeError):
        inspect_signatures.bind_and_validate(inspect_signatures.schedule_job, "sync", retries="bad")
    with pytest.raises(TypeError):
        inspect_signatures.bind_and_validate(inspect_signatures.schedule_job, "sync", 1, True)


def test_ast_analysis_complexity() -> None:
    code = "def f(x):\n    if x > 0 and x < 10:\n        return 1\n    return 0\n"
    report = ast_analysis.analyze_source(code)
    assert report["function_count"] == 1
    assert report["function_complexity"]["f"] == 3


def test_chainmap_userdict_precedence_and_case_folding() -> None:
    defaults = {"host": "a", "port": 1}
    cfg = chainmap_userdict.build_layered_config(defaults=defaults, env={"HOST": "b"}, cli={"Port": 2})
    assert cfg["host"] == "b"
    assert cfg["PORT"] == 2
    assert "port" in cfg
    assert 123 not in cfg.maps[0]
    cfg["NEW_KEY"] = True
    assert "new_key" not in defaults
    assert cfg["new_key"] is True


def test_weakref_cache_evicts_dropped_objects() -> None:
    cache = weakref_cache.WeakObjectCache()
    obj = cache.get_or_create("k1", "data")
    assert cache.get_or_create("k1", "data") is obj
    assert len(cache) == 1
    del obj
    gc.collect()
    assert len(cache) == 0


def test_contextvars_lab_isolates_concurrent_tasks() -> None:
    results = asyncio.run(contextvars_lab.run_concurrent_requests([("r1", 0.01), ("r2", 0.002), ("r3", 0.005)]))
    assert all(bool(r["isolated"]) for r in results)
    assert contextvars_lab.request_id_var.get() == "none"


def test_asyncio_taskgroup_bounded_backpressure() -> None:
    report = asyncio.run(asyncio_taskgroup.run_bounded_pipeline(item_count=10, queue_maxsize=2, workers=3))
    assert report["items_processed"] == 10
    assert report["sum_of_squares"] == sum(i * i for i in range(1, 11))
    assert report["max_observed_depth"] <= 2


def test_memoryview_buffer_in_place_mutation() -> None:
    buf = array("i", [1, 2, 3, 4, 5])
    info = memoryview_buffer.scale_slice_in_place(buf, 1, 4, 10)
    assert list(buf) == [1, 20, 30, 40, 5]
    assert info["slice_values"] == [20, 30, 40]
    sizes = memoryview_buffer.byte_copy_vs_view_size(2048)
    assert sizes["memoryview_obj_size"] < sizes["bytes_copy_size"]


def test_struct_binary_roundtrip_and_errors() -> None:
    header = struct_binary.FrameHeader(version=2, flags=7, msg_id=99, payload_len=512)
    packed = struct_binary.pack_header(header)
    assert len(packed) == 12
    assert struct_binary.unpack_header(packed) == header
    with pytest.raises(ValueError):
        struct_binary.unpack_header(packed[:4])
    with pytest.raises(ValueError):
        struct_binary.unpack_header(b"BAD!" + packed[4:])


def test_bisect_sorted_range_and_percentiles() -> None:
    s = bisect_sorted.SortedSamples([30, 10, 50, 20])
    s.add(40)
    assert s.to_list() == [10, 20, 30, 40, 50]
    assert 30 in s
    assert 35 not in s
    assert s.range_query(20, 40) == [20, 30, 40]
    assert s.percentile(50) == 30
    with pytest.raises(ValueError):
        bisect_sorted.SortedSamples().percentile(50)


def test_exception_groups_partial_handling() -> None:
    res = exception_groups.partition_errors(exception_groups.collect_batch_failures())
    assert len(res["value_errors"]) == 2
    assert len(res["timeout_errors"]) == 1
    assert len(res["unhandled_residuals"]) == 1
    assert "KeyError" in res["unhandled_residuals"][0]


def test_warnings_deprecation_capture() -> None:
    val, records = warnings_deprecation.capture_deprecation(3, 4)
    assert val == 12
    assert len(records) == 1
    assert records[0]["category"] == "LabDeprecationWarning"


def test_gc_generations_collects_cycles() -> None:
    overview = gc_generations.gc_overview()
    assert overview["generation_count"] == 3
    assert overview["is_dict_tracked"] is True
    assert overview["is_int_tuple_tracked"] is False
    report = gc_generations.measure_cycle_reclamation(pair_count=10)
    assert report["alive_after_collect"] == 0
