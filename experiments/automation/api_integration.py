"""Resilient API integration client with retry/backoff, pagination, and local test server."""

from __future__ import annotations

import json
import threading
import time
from collections.abc import Callable
from http.server import BaseHTTPRequestHandler, HTTPServer
from typing import Any

import requests

from experiments._base import build_result, emit_json

EXPERIMENT_META = {
    "id": "AU-005",
    "title": "Resilient REST API Client",
    "category": "automation",
    "problem_statement": (
        "Consume paginated REST endpoints reliably under transient 429/503 responses "
        "without external network fragility during automated CI runs."
    ),
    "explanation": (
        "ResilientAPIClient wraps requests.Session with explicit timeouts, bounded "
        "exponential backoff on retryable status codes (429, 502, 503, 504), and cursor/page "
        "iteration. The self-test spins up an ephemeral localhost HTTP server that deliberately "
        "returns a transient 503 before serving paginated JSON."
    ),
    "time_complexity": "O(pages + retries)",
    "space_complexity": "O(total items returned)",
    "applications": [
        "GitHub / SaaS REST API synchronization jobs",
        "Paginated webhook and audit log collectors",
        "Offline-testable HTTP adapter wrappers",
    ],
    "limitations": [
        "Local demo exercises loopback HTTP rather than live public endpoints.",
        "Production rate-limiters should respect Retry-After headers when present.",
    ],
    "example_input": "GET /items across 2 pages with transient HTTP 503 on first request",
    "example_output": "retries_used=1, items_fetched=4, status='ok'",
}


class ResilientAPIClient:
    """HTTP JSON client with explicit timeouts, retry/backoff, and pagination."""

    RETRY_STATUSES = frozenset({429, 502, 503, 504})

    def __init__(
        self,
        base_url: str,
        *,
        timeout_s: float = 5.0,
        max_retries: int = 3,
        backoff_s: float = 0.05,
        sleep_fn: Callable[[float], None] = time.sleep,
    ) -> None:
        self.base_url = base_url.rstrip("/")
        self.timeout_s = timeout_s
        self.max_retries = max_retries
        self.backoff_s = backoff_s
        self._sleep = sleep_fn
        self.session = requests.Session()
        if "127.0.0.1" in self.base_url or "localhost" in self.base_url:
            self.session.trust_env = False
        self.retries_performed = 0

    def get_json(self, path: str, params: dict[str, Any] | None = None) -> dict[str, Any]:
        url = f"{self.base_url}{path}"
        for attempt in range(self.max_retries + 1):
            resp = self.session.get(url, params=params, timeout=self.timeout_s)
            if resp.status_code in self.RETRY_STATUSES and attempt < self.max_retries:
                self.retries_performed += 1
                self._sleep(self.backoff_s * (2**attempt))
                continue
            resp.raise_for_status()
            data: dict[str, Any] = resp.json()
            return data
        raise RuntimeError(f"Exhausted retries for {path}")

    def fetch_all_pages(self, path: str, *, items_key: str = "items") -> list[Any]:
        collected: list[Any] = []
        page = 1
        while True:
            payload = self.get_json(path, params={"page": page})
            collected.extend(payload.get(items_key, []))
            if not payload.get("has_more"):
                break
            page += 1
        return collected

    def close(self) -> None:
        self.session.close()


def _start_mock_server() -> tuple[HTTPServer, threading.Thread, dict[str, int]]:
    state = {"calls": 0}

    class Handler(BaseHTTPRequestHandler):
        def do_GET(self) -> None:  # noqa: N802
            state["calls"] += 1
            if state["calls"] == 1:
                self.send_response(503)
                self.end_headers()
                self.wfile.write(b'{"error":"temporary"}')
                return
            page = 2 if "page=2" in self.path else 1
            body = (
                {"items": [{"id": 1}, {"id": 2}], "has_more": True}
                if page == 1
                else {"items": [{"id": 3}, {"id": 4}], "has_more": False}
            )
            encoded = json.dumps(body).encode("utf-8")
            self.send_response(200)
            self.send_header("Content-Type", "application/json")
            self.send_header("Content-Length", str(len(encoded)))
            self.end_headers()
            self.wfile.write(encoded)

        def log_message(self, format: str, *args: Any) -> None:  # noqa: A002
            return

    server = HTTPServer(("127.0.0.1", 0), Handler)
    thread = threading.Thread(target=server.serve_forever, daemon=True)
    thread.start()
    return server, thread, state


def run_experiment() -> dict:
    server, thread, state = _start_mock_server()
    try:
        port = server.server_address[1]
        client = ResilientAPIClient(f"http://127.0.0.1:{port}", backoff_s=0.01)
        items = client.fetch_all_pages("/items")
        retries = client.retries_performed
        client.close()
    finally:
        server.shutdown()
        server.server_close()
        thread.join(timeout=2)

    return build_result(
        task_id="AU-005",
        title=EXPERIMENT_META["title"],
        parameters={"pages": 2, "injected_503_on_first_call": True},
        metrics={
            "items_fetched": len(items),
            "retries_performed": retries,
            "total_http_calls": state["calls"],
        },
        observations=[
            "Client recovered automatically from an injected HTTP 503 with exponential backoff.",
            f"Retrieved {len(items)} items across 2 pages in {state['calls']} total HTTP requests.",
        ],
        limitations=list(EXPERIMENT_META["limitations"]),
    )


if __name__ == "__main__":
    emit_json(run_experiment())
