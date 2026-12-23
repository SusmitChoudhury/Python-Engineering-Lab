"""Structured domain exception hierarchy mapped cleanly to HTTP error payloads."""

from __future__ import annotations

from experiments._base import build_result, emit_json

EXPERIMENT_META = {
    "id": "SA-021",
    "title": "Structured Domain Exception Hierarchy",
    "category": "software_architecture",
    "problem_statement": (
        "Replace bare ValueError/RuntimeError strings with typed domain exceptions "
        "carrying stable error codes, HTTP status mappings, and structured details."
    ),
    "explanation": (
        "DomainError acts as the root carrying code, message, http_status, and details. "
        "Subclasses (NotFoundError, ConflictError, ValidationError) let API boundaries "
        "translate domain failures uniformly without inspecting message text."
    ),
    "time_complexity": "O(1) construction and payload serialization",
    "space_complexity": "O(d) for details metadata dictionary",
    "applications": [
        "REST/GraphQL API error envelopes aligned with RFC 7807 Problem Details",
        "Retry policies distinguishing transient vs permanent error classes",
        "Structured observability alerts grouped by stable machine error code",
    ],
    "limitations": [
        "Internal details must be scrubbed before returning payloads to external clients.",
        "Overly deep hierarchies add ceremony without aiding caller error handling.",
    ],
    "example_input": "NotFoundError('order', 'O-99'), ValidationError('email invalid')",
    "example_output": "HTTP 404 / code='NOT_FOUND', HTTP 422 / code='VALIDATION_ERROR'",
}


class DomainError(Exception):
    code = "DOMAIN_ERROR"
    http_status = 400

    def __init__(self, message: str, *, details: dict[str, object] | None = None) -> None:
        super().__init__(message)
        self.message = message
        self.details = dict(details or {})

    def to_payload(self) -> dict[str, object]:
        return {
            "error": {
                "code": self.code,
                "message": self.message,
                "status": self.http_status,
                "details": self.details,
            }
        }


class NotFoundError(DomainError):
    code = "NOT_FOUND"
    http_status = 404

    def __init__(self, resource: str, resource_id: str) -> None:
        super().__init__(
            f"{resource} {resource_id!r} not found",
            details={"resource": resource, "id": resource_id},
        )


class ConflictError(DomainError):
    code = "CONFLICT"
    http_status = 409


class ValidationError(DomainError):
    code = "VALIDATION_ERROR"
    http_status = 422


def map_exception(exc: Exception) -> tuple[int, dict[str, object]]:
    if isinstance(exc, DomainError):
        return exc.http_status, exc.to_payload()
    return 500, {"error": {"code": "INTERNAL_ERROR", "message": "unexpected error", "status": 500}}


def run_experiment() -> dict:
    samples = [
        NotFoundError("order", "O-99"),
        ConflictError("duplicate sku", details={"sku": "K-1"}),
        ValidationError("quantity must be > 0", details={"field": "qty"}),
        RuntimeError("leaky stack detail"),
    ]
    mapped = [{"status": s, "code": p["error"]["code"]} for s, p in (map_exception(e) for e in samples)]  # type: ignore[index]

    return build_result(
        task_id="SA-021",
        title=EXPERIMENT_META["title"],
        parameters={"sample_exceptions": len(samples)},
        metrics={
            "mapped_responses": mapped,
            "unknown_exception_masked": mapped[-1]["status"] == 500,
        },
        observations=[
            "Typed subclasses eliminated fragile string parsing at API boundary handlers.",
            "Unexpected RuntimeError details were masked behind a generic 500 payload.",
        ],
        limitations=list(EXPERIMENT_META["limitations"]),
    )


if __name__ == "__main__":
    emit_json(run_experiment())
