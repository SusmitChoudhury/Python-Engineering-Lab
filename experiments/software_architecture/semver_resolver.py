"""Semantic Versioning (SemVer 2.0) parser, comparator, and caret/tilde constraint resolver."""

from __future__ import annotations

import re
from dataclasses import dataclass

from experiments._base import build_result, emit_json

EXPERIMENT_META = {
    "id": "SA-024",
    "title": "SemVer 2.0 Parser & Range Resolver",
    "category": "software_architecture",
    "problem_statement": (
        "Parse SemVer 2.0 version strings with optional prerelease tags, compare precedence "
        "accurately, and select the highest compatible version matching ^ or ~ constraints."
    ),
    "explanation": (
        "Splits major.minor.patch[-prerelease] and ignores +build metadata during ordering. "
        "Prerelease versions rank strictly below their matching normal release. Caret (^x.y.z) "
        "locks the leftmost non-zero component; tilde (~x.y.z) locks major and minor."
    ),
    "time_complexity": "O(V log V) to select highest matching version from V candidates",
    "space_complexity": "O(V)",
    "applications": [
        "Package and plugin dependency resolvers",
        "API version compatibility checks",
        "Automated release-tag sorting",
    ],
    "limitations": [
        "Supports single ^, ~, >=, == constraints; compound boolean expressions are excluded.",
        "Prerelease versions are excluded from caret/tilde ranges unless explicitly matched.",
    ],
    "example_input": "Select highest match for '^1.4.2' among ['1.3.9', '1.4.2', '1.9.0', '2.0.0']",
    "example_output": "'1.9.0'",
}

_SEMVER_RE = re.compile(
    r"^(?P<major>0|[1-9]\d*)\.(?P<minor>0|[1-9]\d*)\.(?P<patch>0|[1-9]\d*)"
    r"(?:-(?P<pre>[0-9A-Za-z.-]+))?(?:\+[0-9A-Za-z.-]+)?$"
)


@dataclass(frozen=True)
class SemVer:
    major: int
    minor: int
    patch: int
    prerelease: tuple[int | str, ...] = ()

    @classmethod
    def parse(cls, raw: str) -> SemVer:
        m = _SEMVER_RE.match(raw.strip().lstrip("v"))
        if not m:
            raise ValueError(f"Invalid SemVer: {raw!r}")
        pre_raw = m.group("pre")
        pre: tuple[int | str, ...] = ()
        if pre_raw:
            parts: list[int | str] = []
            for p in pre_raw.split("."):
                parts.append(int(p) if p.isdigit() else p)
            pre = tuple(parts)
        return cls(int(m.group("major")), int(m.group("minor")), int(m.group("patch")), pre)

    def _sort_key(self) -> tuple[int, int, int, int, tuple[tuple[int, int | str], ...]]:
        is_stable = 1 if not self.prerelease else 0
        pre_key = tuple((0, p) if isinstance(p, int) else (1, p) for p in self.prerelease)
        return (self.major, self.minor, self.patch, is_stable, pre_key)

    def __lt__(self, other: SemVer) -> bool:
        return self._sort_key() < other._sort_key()

    def __str__(self) -> str:
        base = f"{self.major}.{self.minor}.{self.patch}"
        return f"{base}-{'.'.join(str(p) for p in self.prerelease)}" if self.prerelease else base


def satisfies(version: SemVer, spec: str) -> bool:
    s = spec.strip()
    if s.startswith("^"):
        lo = SemVer.parse(s[1:])
        if version.prerelease:
            return False
        if lo.major > 0:
            hi = SemVer(lo.major + 1, 0, 0)
        elif lo.minor > 0:
            hi = SemVer(0, lo.minor + 1, 0)
        else:
            hi = SemVer(0, 0, lo.patch + 1)
        return not (version < lo) and version < hi
    if s.startswith("~"):
        lo = SemVer.parse(s[1:])
        if version.prerelease:
            return False
        hi = SemVer(lo.major, lo.minor + 1, 0)
        return not (version < lo) and version < hi
    if s.startswith(">="):
        return not (version < SemVer.parse(s[2:]))
    target = SemVer.parse(s[2:] if s.startswith("==") else s)
    return version == target


def resolve_highest(candidates: list[str], spec: str) -> str | None:
    matched = [v for raw in candidates if satisfies((v := SemVer.parse(raw)), spec)]
    return str(max(matched)) if matched else None


def run_experiment() -> dict:
    versions = ["1.3.9", "1.4.2", "1.8.4", "1.9.0-rc.1", "1.9.0", "2.0.0"]
    caret_best = resolve_highest(versions, "^1.4.2")
    tilde_best = resolve_highest(versions, "~1.4.2")
    pre_less = SemVer.parse("1.9.0-rc.1") < SemVer.parse("1.9.0")

    return build_result(
        task_id="SA-024",
        title=str(EXPERIMENT_META["title"]),
        parameters={"candidates": len(versions)},
        metrics={
            "caret_1_4_2_match": caret_best,
            "tilde_1_4_2_match": tilde_best,
            "prerelease_below_release": pre_less,
        },
        observations=[
            f"Caret ^1.4.2 selected {caret_best} while excluding breaking 2.0.0.",
            "Tilde ~1.4.2 restricted resolution to the 1.4.x patch line.",
        ],
        limitations=list(EXPERIMENT_META["limitations"]),
    )


if __name__ == "__main__":
    emit_json(run_experiment())
