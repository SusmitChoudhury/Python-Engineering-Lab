"""Hierarchical Role-Based Access Control (RBAC) permission evaluator."""

from __future__ import annotations

from collections import deque
from typing import Any

from experiments._base import build_result, emit_json

EXPERIMENT_META = {
    "id": "SC-025",
    "title": "Hierarchical RBAC Evaluator",
    "category": "security_cryptography",
    "problem_statement": (
        "Resolve effective permissions for users across inherited role hierarchies while "
        "safely handling cyclic role graphs and explicit least-privilege deny-by-default."
    ),
    "explanation": (
        "Each role declares direct permissions and parent roles it inherits from. Effective "
        "permission lookup traverses the role graph via BFS with a visited set to prevent "
        "infinite loops on accidental inheritance cycles, returning False unless granted."
    ),
    "time_complexity": "O(R + E) per evaluation for R roles and E inheritance edges",
    "space_complexity": "O(R + P) visited roles and collected permissions",
    "applications": [
        "Multi-tenant SaaS authorization checks",
        "Cloud IAM role inheritance evaluation",
        "Internal admin dashboard permission gates",
    ],
    "limitations": [
        "Pure role permissions do not model resource ownership or runtime context (see ABAC).",
        "No explicit deny overrides; strictly additive grant union.",
    ],
    "example_input": "roles={viewer, editor->viewer, admin->editor}; check('editor', 'doc:read')",
    "example_output": "True (inherited from viewer); check('editor', 'user:delete') -> False",
}


class RbacEngine:
    """Least-privilege hierarchical RBAC policy evaluator with cycle protection."""

    def __init__(self) -> None:
        self._perms: dict[str, set[str]] = {}
        self._parents: dict[str, set[str]] = {}

    def define_role(
        self, role: str, *, permissions: set[str] | None = None, inherits: set[str] | None = None
    ) -> None:
        self._perms[role] = set(permissions or ())
        self._parents[role] = set(inherits or ())

    def effective_permissions(self, assigned_roles: set[str]) -> set[str]:
        visited: set[str] = set()
        queue = deque(assigned_roles)
        perms: set[str] = set()
        while queue:
            role = queue.popleft()
            if role in visited or role not in self._perms:
                continue
            visited.add(role)
            perms.update(self._perms[role])
            for parent in self._parents.get(role, ()):
                if parent not in visited:
                    queue.append(parent)
        return perms

    def is_allowed(self, assigned_roles: set[str], permission: str) -> bool:
        return permission in self.effective_permissions(assigned_roles)


def run_experiment() -> dict[str, Any]:
    rbac = RbacEngine()
    rbac.define_role("viewer", permissions={"doc:read", "report:view"})
    rbac.define_role("editor", permissions={"doc:write"}, inherits={"viewer"})
    rbac.define_role("auditor", permissions={"audit:read"}, inherits={"viewer"})
    rbac.define_role("admin", permissions={"user:manage"}, inherits={"editor", "auditor"})
    return build_result(
        task_id=EXPERIMENT_META["id"],
        title=EXPERIMENT_META["title"],
        parameters={"roles": ["viewer", "editor", "auditor", "admin"]},
        metrics={
            "editor_can_read": rbac.is_allowed({"editor"}, "doc:read"),
            "editor_can_manage_users": rbac.is_allowed({"editor"}, "user:manage"),
            "admin_effective_permissions": sorted(rbac.effective_permissions({"admin"})),
            "unknown_role_allowed": rbac.is_allowed({"guest"}, "doc:read"),
        },
        observations=[
            "Diamond inheritance (admin -> editor/auditor -> viewer) deduplicated permissions cleanly.",
            "Unknown role defaulted to deny with zero granted permissions.",
        ],
        limitations=list(EXPERIMENT_META["limitations"]),
    )


if __name__ == "__main__":
    emit_json(run_experiment())
