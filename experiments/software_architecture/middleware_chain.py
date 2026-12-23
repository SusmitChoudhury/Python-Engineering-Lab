"""Chain of Responsibility middleware pipeline with short-circuit support."""

from __future__ import annotations

from collections.abc import Callable
from dataclasses import dataclass, field

from experiments._base import build_result, emit_json

EXPERIMENT_META = {
    "id": "SA-006",
    "title": "Middleware Chain of Responsibility",
    "category": "software_architecture",
    "problem_statement": (
        "Compose cross-cutting request concerns (auth, rate limiting, header tagging) "
        "in onion-style middleware layers where any layer can short-circuit processing."
    ),
    "explanation": (
        "Each middleware receives (request, call_next) and may inspect or mutate the "
        "request before delegating, short-circuit by returning a response early, or "
        "augment the response on the unwind path."
    ),
    "time_complexity": "O(m) wrapping depth for m middleware layers",
    "space_complexity": "O(m) call stack frames during dispatch",
    "applications": [
        "HTTP/ASGI/WSGI request pipelines (auth, CORS, logging, tracing)",
        "RPC interceptors enforcing deadlines and retries",
        "Message-consumer pre/post processing filters",
    ],
    "limitations": [
        "Middleware execution order is implicit and bugs arise from misordered layers.",
        "Deep chains increase stack frames and make tracing harder without trace logs.",
    ],
    "example_input": "GET /items with valid token vs missing token",
    "example_output": "valid->200 with X-Trace header; missing->401 short-circuit",
}


@dataclass(slots=True)
class Request:
    path: str
    headers: dict[str, str] = field(default_factory=dict)


@dataclass(slots=True)
class Response:
    status: int
    body: str
    headers: dict[str, str] = field(default_factory=dict)


type Handler = Callable[[Request], Response]
type Middleware = Callable[[Request, Handler], Response]


def build_chain(middlewares: list[Middleware], terminal: Handler) -> Handler:
    app = terminal
    for mw in reversed(middlewares):
        next_handler = app

        def wrapped(req: Request, _mw: Middleware = mw, _nxt: Handler = next_handler) -> Response:
            return _mw(req, _nxt)

        app = wrapped
    return app


def run_experiment() -> dict:
    trace: list[str] = []

    def trace_mw(req: Request, call_next: Handler) -> Response:
        trace.append(f"enter:{req.path}")
        resp = call_next(req)
        resp.headers["X-Trace"] = "ok"
        trace.append(f"exit:{resp.status}")
        return resp

    def auth_mw(req: Request, call_next: Handler) -> Response:
        if req.headers.get("Authorization") != "Bearer valid":
            return Response(401, "unauthorized")
        return call_next(req)

    app = build_chain([trace_mw, auth_mw], lambda req: Response(200, f"served:{req.path}"))
    ok_resp = app(Request("/items", {"Authorization": "Bearer valid"}))
    bad_resp = app(Request("/admin", {}))

    return build_result(
        task_id="SA-006",
        title=EXPERIMENT_META["title"],
        parameters={"middleware_count": 2, "requests": 2},
        metrics={
            "authorized_status": ok_resp.status,
            "authorized_body": ok_resp.body,
            "unauthorized_status": bad_resp.status,
            "unauthorized_has_trace_header": "X-Trace" in bad_resp.headers,
            "trace_log": trace,
        },
        observations=[
            "Auth middleware short-circuited the unauthenticated call before hitting the handler.",
            "Outer trace middleware still unwound and attached X-Trace on both responses.",
        ],
        limitations=list(EXPERIMENT_META["limitations"]),
    )


if __name__ == "__main__":
    emit_json(run_experiment())
