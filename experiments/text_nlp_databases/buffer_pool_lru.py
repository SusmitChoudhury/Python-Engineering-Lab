"""Fixed-frame database LRU page buffer pool with pin counts and dirty flush tracking."""

from __future__ import annotations

from collections import OrderedDict
from dataclasses import dataclass

from experiments._base import build_result, emit_json

EXPERIMENT_META = {
    "id": "TN-026",
    "title": "Database LRU Page Buffer Pool",
    "category": "text_nlp_databases",
    "problem_statement": (
        "Cache fixed disk pages in a bounded RAM frame pool, respecting page pinning and "
        "tracking dirty writebacks on eviction."
    ),
    "explanation": (
        "Uses an OrderedDict to track unpinned vs pinned frames in O(1). Pinned pages "
        "cannot be evicted until unpinned. When a dirty unpinned victim is evicted, its "
        "modified bytes are flushed back to the backing disk map."
    ),
    "time_complexity": "O(1) average fetch/unpin; O(pool_size) worst-case victim scan if pinned",
    "space_complexity": "O(capacity_frames)",
    "applications": [
        "Relational database buffer managers",
        "B-tree page caching layers",
        "Virtual memory page-replacement simulation",
    ],
    "limitations": [
        "LRU can suffer sequential-scan pollution compared to Clock-Sweep or 2Q/LRU-K.",
        "Simulates disk backing with an in-memory dictionary.",
    ],
    "example_input": "Capacity=3 frames, pin page 1, access pages [1, 2, 3, 4, 2]",
    "example_output": "pinned page 1 retained; hit/miss & dirty flush counters exact",
}


@dataclass
class _Frame:
    page_id: int
    data: str
    pin_count: int = 0
    dirty: bool = False


class BufferPoolManager:
    def __init__(self, capacity: int, disk: dict[int, str]) -> None:
        if capacity <= 0:
            raise ValueError("capacity must be positive")
        self.capacity = capacity
        self.disk = disk
        self.frames: OrderedDict[int, _Frame] = OrderedDict()
        self.hits = 0
        self.misses = 0
        self.flushes = 0

    def fetch_page(self, page_id: int) -> _Frame:
        if page_id in self.frames:
            self.hits += 1
            frame = self.frames[page_id]
            frame.pin_count += 1
            self.frames.move_to_end(page_id)
            return frame

        self.misses += 1
        if len(self.frames) >= self.capacity:
            self._evict_one()
        content = self.disk.get(page_id, f"empty-{page_id}")
        frame = _Frame(page_id=page_id, data=content, pin_count=1, dirty=False)
        self.frames[page_id] = frame
        return frame

    def unpin_page(self, page_id: int, *, is_dirty: bool = False, new_data: str | None = None) -> None:
        frame = self.frames[page_id]
        if is_dirty:
            frame.dirty = True
            if new_data is not None:
                frame.data = new_data
        if frame.pin_count > 0:
            frame.pin_count -= 1

    def _evict_one(self) -> None:
        for pid, frame in list(self.frames.items()):
            if frame.pin_count == 0:
                if frame.dirty:
                    self.disk[pid] = frame.data
                    self.flushes += 1
                del self.frames[pid]
                return
        raise RuntimeError("All buffer pool frames are pinned; cannot evict")


def run_experiment() -> dict:
    disk = {i: f"disk-page-{i}" for i in range(1, 8)}
    pool = BufferPoolManager(capacity=3, disk=disk)
    p1 = pool.fetch_page(1)  # stays pinned!
    _ = p1
    pool.fetch_page(2)
    pool.unpin_page(2, is_dirty=True, new_data="modified-page-2")
    pool.fetch_page(3)
    pool.unpin_page(3)
    pool.fetch_page(4)  # must evict 2 (unpinned & oldest) and flush dirty page 2!
    pool.unpin_page(4)
    pool.fetch_page(1)  # hit on pinned page 1

    return build_result(
        task_id="TN-026",
        title=str(EXPERIMENT_META["title"]),
        parameters={"capacity_frames": 3},
        metrics={
            "hits": pool.hits,
            "misses": pool.misses,
            "dirty_flushes": pool.flushes,
            "pinned_page_1_retained": 1 in pool.frames,
            "disk_page_2_flushed": disk[2],
        },
        observations=[
            "Pinned page 1 remained resident while LRU evicted dirty unpinned page 2.",
            "Dirty victim page 2 flushed its updated payload cleanly back to simulated disk.",
        ],
        limitations=list(EXPERIMENT_META["limitations"]),
    )


if __name__ == "__main__":
    emit_json(run_experiment())
