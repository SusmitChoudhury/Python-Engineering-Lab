"""Unit tests for extended Automation experiments (AU-007 through AU-031)."""

from __future__ import annotations

import ast
import importlib
import json
import zipfile
from datetime import datetime
from graphlib import CycleError
from pathlib import Path

import pytest
from experiments.automation import (
    alert_router,
    archive_integrity,
    ascii_table_formatter,
    backup_rotation,
    batch_renamer,
    circuit_breaker,
    cli_subcommand_audit,
    conventional_commits,
    cron_parser,
    dag_task_runner,
    email_mime_builder,
    env_config_loader,
    health_aggregator,
    ini_toml_migrator,
    job_lockfile,
    markdown_link_checker,
    polling_watcher,
    regex_extractors,
    secret_redactor,
    sliding_window_limiter,
    template_renderer,
    token_bucket,
    tree_snapshot_diff,
    unified_diff_patch,
    webhook_hmac,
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

AU_MODULES = [
    ("tree_snapshot_diff", "AU-007"),
    ("env_config_loader", "AU-008"),
    ("template_renderer", "AU-009"),
    ("cron_parser", "AU-010"),
    ("circuit_breaker", "AU-011"),
    ("webhook_hmac", "AU-012"),
    ("batch_renamer", "AU-013"),
    ("markdown_link_checker", "AU-014"),
    ("archive_integrity", "AU-015"),
    ("ini_toml_migrator", "AU-016"),
    ("regex_extractors", "AU-017"),
    ("cli_subcommand_audit", "AU-018"),
    ("token_bucket", "AU-019"),
    ("sliding_window_limiter", "AU-020"),
    ("dag_task_runner", "AU-021"),
    ("secret_redactor", "AU-022"),
    ("alert_router", "AU-023"),
    ("health_aggregator", "AU-024"),
    ("job_lockfile", "AU-025"),
    ("unified_diff_patch", "AU-026"),
    ("ascii_table_formatter", "AU-027"),
    ("polling_watcher", "AU-028"),
    ("backup_rotation", "AU-029"),
    ("email_mime_builder", "AU-030"),
    ("conventional_commits", "AU-031"),
]


@pytest.mark.parametrize(("stem", "task_id"), AU_MODULES)
def test_automation_ext_meta_and_runner(stem: str, task_id: str) -> None:
    path = Path("experiments/automation") / f"{stem}.py"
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
    assert meta_literal["category"] == "automation"

    mod = importlib.import_module(f"experiments.automation.{stem}")
    result = mod.run_experiment()
    assert result["status"] == "ok"
    assert result["task_id"] == task_id
    assert result["title"] == meta_literal["title"]


def test_tree_snapshot_diff_detects_all_changes(tmp_path: Path) -> None:
    (tmp_path / "keep.txt").write_text("k", encoding="utf-8")
    (tmp_path / "mod.txt").write_text("v1", encoding="utf-8")
    (tmp_path / "del.txt").write_text("d", encoding="utf-8")
    before = tree_snapshot_diff.snapshot_tree(tmp_path)

    (tmp_path / "mod.txt").write_text("v2", encoding="utf-8")
    (tmp_path / "del.txt").unlink()
    (tmp_path / "add.txt").write_text("a", encoding="utf-8")
    after = tree_snapshot_diff.snapshot_tree(tmp_path)

    assert tree_snapshot_diff.diff_snapshots(before, after) == {
        "added": ["add.txt"],
        "removed": ["del.txt"],
        "modified": ["mod.txt"],
        "unchanged": ["keep.txt"],
    }


def test_env_config_loader_parse_and_validate() -> None:
    raw = env_config_loader.parse_dotenv("# comment\nexport PORT=9000\nFLAG='yes'\nRATIO=0.5\n")
    typed = env_config_loader.load_typed_config(
        raw,
        {"PORT": int, "FLAG": bool, "RATIO": float},
        required=("PORT",),
    )
    assert typed == {"PORT": 9000, "FLAG": True, "RATIO": 0.5}
    with pytest.raises(ValueError):
        env_config_loader.load_typed_config(raw, {"MISSING": str}, required=("MISSING",))
    with pytest.raises(ValueError):
        env_config_loader.load_typed_config({"FLAG": "maybe"}, {"FLAG": bool})


def test_template_renderer_escape_and_strict() -> None:
    out = template_renderer.render_template("<b>{{ name }}</b>", {"name": "<x&y>"})
    assert out == "<b>&lt;x&amp;y&gt;</b>"
    assert template_renderer.render_template("{{ a }} {{ b }}", {"a": 1}, strict=False) == "1 {{ b }}"
    with pytest.raises(KeyError):
        template_renderer.render_template("{{ missing }}", {}, strict=True)
    assert template_renderer.extract_variables("{{ b }} {{ a }} {{ b }}") == ["a", "b"]


def test_cron_parser_matches_and_next_run() -> None:
    sched = cron_parser.CronSchedule.parse("*/30 9-10 * * 1-5")
    assert sched.matches(datetime(2026, 12, 1, 9, 30)) is True
    assert sched.matches(datetime(2026, 12, 5, 9, 30)) is False  # Saturday
    assert sched.next_run(datetime(2026, 12, 4, 10, 30)) == datetime(2026, 12, 7, 9, 0)
    with pytest.raises(ValueError):
        cron_parser.CronSchedule.parse("bad cron")


def test_circuit_breaker_full_lifecycle() -> None:
    clock = {"t": 0.0}
    cb = circuit_breaker.CircuitBreaker(failure_threshold=2, recovery_timeout=5.0, clock=lambda: clock["t"])

    def boom() -> None:
        raise RuntimeError("down")

    for _ in range(2):
        with pytest.raises(RuntimeError):
            cb.call(boom)
    assert cb.state == "open"
    with pytest.raises(circuit_breaker.CircuitOpenError):
        cb.call(lambda: "ok")
    clock["t"] = 5.0
    assert cb.state == "half_open"
    assert cb.call(lambda: "ok") == "ok"
    assert cb.state == "closed"


def test_webhook_hmac_sign_and_verify() -> None:
    sig = webhook_hmac.sign_webhook("s3cr3t", b"hello", 1000)
    assert webhook_hmac.verify_webhook("s3cr3t", b"hello", 1000, sig, now=1100) is True
    assert webhook_hmac.verify_webhook("s3cr3t", b"hell!", 1000, sig, now=1100) is False
    assert webhook_hmac.verify_webhook("s3cr3t", b"hello", 1000, sig, now=2000, tolerance_seconds=60) is False


def test_batch_renamer_dry_run_and_collision(tmp_path: Path) -> None:
    (tmp_path / "a_1.txt").write_text("1", encoding="utf-8")
    (tmp_path / "a_2.txt").write_text("2", encoding="utf-8")
    preview = batch_renamer.execute_renames(tmp_path, r"^a_(\d+)\.txt$", r"b_\1.txt", apply=False)
    assert preview == [("a_1.txt", "b_1.txt"), ("a_2.txt", "b_2.txt")]
    assert (tmp_path / "a_1.txt").exists()
    with pytest.raises(ValueError):
        batch_renamer.plan_renames(tmp_path, r"^a_\d+\.txt$", "same.txt")
    batch_renamer.execute_renames(tmp_path, r"^a_(\d+)\.txt$", r"b_\1.txt", apply=True)
    assert sorted(p.name for p in tmp_path.iterdir()) == ["b_1.txt", "b_2.txt"]


def test_markdown_link_checker_flags_broken_and_escape(tmp_path: Path) -> None:
    (tmp_path / "a.md").write_text("[ok](b.md#h) [bad](nope.md) [esc](../out.md) [ext](https://a.test)", encoding="utf-8")
    (tmp_path / "b.md").write_text("# b\n", encoding="utf-8")
    report = markdown_link_checker.check_markdown_links(tmp_path)
    assert report["valid_links"] == 1
    assert report["skipped_external"] == 1
    broken = report["broken_links"]
    assert isinstance(broken, list)
    assert {b["reason"] for b in broken} == {"missing", "escapes_root"}


def test_archive_integrity_zip_and_tar_tamper(tmp_path: Path) -> None:
    src = tmp_path / "src"
    src.mkdir()
    (src / "data.txt").write_text("payload", encoding="utf-8")
    zip_path = tmp_path / "out.zip"
    tar_path = tmp_path / "out.tar.gz"
    archive_integrity.build_archive(src, zip_path)
    archive_integrity.build_tar_archive(src, tar_path)
    assert archive_integrity.verify_archive(zip_path)["valid"] is True
    assert archive_integrity.verify_tar_archive(tar_path)["valid"] is True

    tampered = tmp_path / "bad.zip"
    with zipfile.ZipFile(zip_path, "r") as zin, zipfile.ZipFile(tampered, "w") as zout:
        for name in zin.namelist():
            content = b"corrupted" if name == "data.txt" else zin.read(name)
            zout.writestr(name, content)
    assert archive_integrity.verify_archive(tampered)["valid"] is False


def test_ini_toml_migrator_preserves_case_and_types() -> None:
    ini = "[app]\nName = demo\nPort = 8080\nEnabled = true\nRatio = 1.25\n"
    data = ini_toml_migrator.ini_to_dict(ini)
    assert data == {"app": {"Name": "demo", "Port": 8080, "Enabled": True, "Ratio": 1.25}}
    assert json.loads(ini_toml_migrator.ini_to_json(ini)) == data


def test_regex_extractors_filters_invalid_ip() -> None:
    text = "See https://example.com/a. 2026-12-01 v1.2.3-rc1 10.0.0.8 256.1.1.1"
    entities = regex_extractors.extract_entities(text)
    assert entities["urls"] == ["https://example.com/a"]
    assert entities["dates"] == ["2026-12-01"]
    assert entities["semver"] == ["1.2.3-rc1"]
    assert entities["ipv4"] == ["10.0.0.8"]


def test_cli_subcommand_audit_detects_missing_help() -> None:
    audit = cli_subcommand_audit.audit_parser(cli_subcommand_audit.build_sample_parser())
    assert set(audit["subcommands"]) == {"sync", "report"}
    assert audit["subcommands"]["report"]["missing_help"] == ["--format"]


def test_token_bucket_burst_and_refill() -> None:
    now = {"t": 0.0}
    tb = token_bucket.TokenBucket(capacity=2, refill_rate=2.0, clock=lambda: now["t"])
    assert [tb.allow(), tb.allow(), tb.allow()] == [True, True, False]
    now["t"] = 0.5
    assert tb.allow() is True
    assert tb.allow() is False


def test_sliding_window_limiter_rolling_expiry() -> None:
    now = {"t": 0.0}
    sw = sliding_window_limiter.SlidingWindowLimiter(max_requests=2, window_seconds=10.0, clock=lambda: now["t"])
    assert sw.allow() is True
    now["t"] = 6.0
    assert sw.allow() is True
    now["t"] = 9.0
    assert sw.allow() is False
    now["t"] = 10.1
    assert sw.allow() is True


def test_dag_task_runner_skip_and_cycle() -> None:
    res = dag_task_runner.run_dag(
        {"a": set(), "b": {"a"}, "c": set()},
        {"a": lambda _: (_ for _ in ()).throw(RuntimeError("boom")), "b": lambda _: 1, "c": lambda _: 2},
    )
    assert res["statuses"]["a"] == "failed:RuntimeError"
    assert res["statuses"]["b"] == "skipped"
    assert res["statuses"]["c"] == "ok"
    with pytest.raises(CycleError):
        dag_task_runner.run_dag({"x": {"y"}, "y": {"x"}}, {"x": lambda _: 1, "y": lambda _: 2})


def test_secret_redactor_masks_all_rules() -> None:
    text = "Bearer tok123 password=abc https://u:pw@host.local ghp_ABCDEF123456"
    cleaned, counts = secret_redactor.redact_secrets(text)
    for raw in ("tok123", "abc", ":pw@", "ghp_ABCDEF123456"):
        assert raw not in cleaned
    assert sum(counts.values()) == 4


def test_alert_router_dedup_window() -> None:
    router = alert_router.AlertRouter(dedup_window=60.0)
    a1 = alert_router.Alert("api", "500", "critical", "err", 0.0)
    a2 = alert_router.Alert("api", "500", "critical", "err", 30.0)
    a3 = alert_router.Alert("api", "500", "critical", "err", 61.0)
    assert router.route(a1) == ("log", "slack", "pager")
    assert router.route(a2) == ()
    assert router.route(a3) == ("log", "slack", "pager")
    assert router.suppressed_count == 1


def test_health_aggregator_verdicts() -> None:
    assert health_aggregator.run_health_checks({"db": (lambda: True, True)})["overall_status"] == "healthy"
    assert health_aggregator.run_health_checks({"c": (lambda: False, False)})["overall_status"] == "degraded"
    assert health_aggregator.run_health_checks({"db": (lambda: False, True)})["overall_status"] == "unhealthy"


def test_job_lockfile_exclusive_and_stale(tmp_path: Path) -> None:
    lock = tmp_path / "run.lock"
    with job_lockfile.JobLock(lock, ttl_seconds=30.0), pytest.raises(job_lockfile.LockHeldError):
        job_lockfile.JobLock(lock, ttl_seconds=30.0).acquire()
    assert not lock.exists()
    lock.write_text(json.dumps({"pid": 1, "created_at": 0.0, "token": "old"}), encoding="utf-8")
    with job_lockfile.JobLock(lock, ttl_seconds=5.0):
        assert lock.exists()
    assert not lock.exists()


def test_unified_diff_patch_counts() -> None:
    res = unified_diff_patch.generate_unified_patch("a\nb\n", "a\nc\nd\n")
    assert res["added_lines"] == 2
    assert res["removed_lines"] == 1
    assert res["hunk_count"] == 1
    assert res["identical"] is False


def test_ascii_table_formatter_alignment_and_escape() -> None:
    headers = ["Name", "Count"]
    rows = [["a|b", 12], ["long", 3]]
    ascii_tbl = ascii_table_formatter.format_ascii_table(headers, rows)
    md_tbl = ascii_table_formatter.format_markdown_table(headers, rows)
    assert "  12 |" in ascii_tbl
    assert "a\\|b" in md_tbl
    assert "---:" in md_tbl


def test_polling_watcher_ignores_identical_rewrite(tmp_path: Path) -> None:
    f = tmp_path / "a.txt"
    f.write_text("hello", encoding="utf-8")
    watcher = polling_watcher.PollingWatcher(tmp_path)
    assert watcher.prime() == 1
    f.write_text("hello", encoding="utf-8")
    assert watcher.poll() == {"created": [], "modified": [], "deleted": []}
    f.write_text("world", encoding="utf-8")
    assert watcher.poll()["modified"] == ["a.txt"]


def test_backup_rotation_keeps_newest(tmp_path: Path) -> None:
    for i in range(1, 5):
        (tmp_path / f"backup-0{i}.bak").write_text(str(i), encoding="utf-8")
    dry = backup_rotation.rotate_backups(tmp_path, keep_latest=2, apply=False)
    assert dry["kept"] == ["backup-04.bak", "backup-03.bak"]
    assert len(list(tmp_path.glob("backup-*.bak"))) == 4
    backup_rotation.rotate_backups(tmp_path, keep_latest=2, apply=True)
    assert sorted(p.name for p in tmp_path.glob("backup-*.bak")) == ["backup-03.bak", "backup-04.bak"]


def test_email_mime_builder_roundtrip() -> None:
    msg = email_mime_builder.build_mime_message(
        sender="a@lab.local",
        recipient="b@lab.local",
        subject="Status",
        text_body="ok",
        html_body="<p>ok</p>",
        attachments=[("r.txt", b"hello", "text", "plain")],
    )
    info = email_mime_builder.inspect_serialized_message(msg.as_bytes())
    assert info["is_multipart"] is True
    assert info["attachment_names"] == ["r.txt"]
    assert info["subject"] == "Status"


def test_conventional_commits_grouping_and_bump() -> None:
    assert conventional_commits.parse_commit("bad line") is None
    cl = conventional_commits.build_changelog(["feat(core): add api", "fix!: drop old", "misc"])
    assert cl["recommended_bump"] == "major"
    assert cl["invalid"] == ["misc"]
    assert len(cl["breaking"]) == 1  # type: ignore[arg-type]
    assert conventional_commits.build_changelog(["fix: bug"])["recommended_bump"] == "patch"
    assert conventional_commits.build_changelog(["feat: new"])["recommended_bump"] == "minor"
    assert conventional_commits.build_changelog(["docs: readme"])["recommended_bump"] == "none"
