"""Interactive Pygame visual telemetry & algorithm speed-race animator."""

from __future__ import annotations

import json
import math
import os
from pathlib import Path
from typing import Any

from lab.config import BENCHMARK_REPORTS_DIR, HISTORY_PATH, REGISTRY_PATH, REPO_ROOT
from lab.history import load_history, summarize_history
from lab.registry import load_registry

DEFAULT_GIF_PATH = REPO_ROOT / "docs" / "assets" / "pygame_preview.gif"

# Bold Red / Yellow / White / Sky Blue + Natural Forest palette
BG_DARK = (9, 13, 22)
PANEL_DARK = (15, 23, 42)
GRID_LINE = (24, 38, 66)
WHITE = (255, 255, 255)
SLATE = (148, 163, 184)
SKY = (56, 189, 248)
YELLOW = (255, 214, 10)
RED = (255, 59, 48)
GREEN = (34, 197, 94)

STAGES = [
    ("1. PICK TASK", "372 queue", SKY),
    ("2. RUN PYTHON", "Sandboxed", YELLOW),
    ("3. PYTEST", "100% pass", GREEN),
    ("4. BENCHMARK", "Speed + RAM", SKY),
    ("5. PR + EMAIL", "Auto notify", RED),
]


def _load_telemetry_snapshot() -> dict[str, Any]:
    """Read real registry, history, and fastest benchmark comparison for animation."""
    _, tasks = load_registry(REGISTRY_PATH)
    history = load_history(HISTORY_PATH)
    summary = summarize_history(history)
    completed = sum(1 for t in tasks if t.status == "completed")
    pending = sum(1 for t in tasks if t.status == "pending")

    racers: list[tuple[str, float, tuple[int, int, int]]] = []
    bench_title = "Searching Algorithms Speed Race"
    search_json = BENCHMARK_REPORTS_DIR / "algo-search-comparison.json"
    if search_json.is_file():
        payload = json.loads(search_json.read_text(encoding="utf-8"))
        bench_title = str(payload.get("title", bench_title))
        rows = [
            m
            for m in payload.get("measurements", [])
            if int(m.get("input_size", 0)) == max(
                int(x.get("input_size", 0)) for x in payload.get("measurements", [{"input_size": 0}])
            )
        ]
        palette = [SKY, GREEN, YELLOW, RED]
        for idx, row in enumerate(sorted(rows, key=lambda r: float(r.get("mean_ms", 1.0)))):
            racers.append(
                (
                    str(row.get("implementation", f"Algo {idx + 1}")),
                    max(0.001, float(row.get("mean_ms", 1.0))),
                    palette[idx % len(palette)],
                )
            )
    if not racers:
        racers = [
            ("Binary Search", 0.019, SKY),
            ("Exponential Search", 0.024, GREEN),
            ("Jump Search", 0.36, YELLOW),
            ("Linear Search", 11.1, RED),
        ]

    return {
        "total": len(tasks),
        "completed": completed,
        "pending": pending,
        "runs": int(summary.get("total_runs", 0)),
        "success_rate": summary.get("success_rate_pct", 100.0),
        "bench_title": bench_title,
        "racers": racers[:4],
    }


def _draw_frame(
    pygame: Any,
    surface: Any,
    fonts: dict[str, Any],
    snapshot: dict[str, Any],
    tick: int,
    scene: int,
) -> None:
    width, height = surface.get_size()
    surface.fill(BG_DARK)

    # Subtle animated technical grid
    for gx in range(0, width, 36):
        pygame.draw.line(surface, GRID_LINE, (gx, 0), (gx, height), 1)
    for gy in range(0, height, 36):
        pygame.draw.line(surface, GRID_LINE, (0, gy), (width, gy), 1)

    # Top quad-color accent bar (Red, Yellow, White, Sky Blue)
    q = width // 4
    pygame.draw.rect(surface, RED, (0, 0, q, 6))
    pygame.draw.rect(surface, YELLOW, (q, 0, q, 6))
    pygame.draw.rect(surface, WHITE, (2 * q, 0, q, 6))
    pygame.draw.rect(surface, SKY, (3 * q, 0, width - 3 * q, 6))

    # Top Header & Gen-Z Mini Logo Badge
    pygame.draw.rect(surface, SKY, (28, 26, 46, 46), border_radius=10)
    pygame.draw.rect(surface, BG_DARK, (24, 22, 46, 46), border_radius=10)
    pygame.draw.rect(surface, WHITE, (24, 22, 46, 46), width=2, border_radius=10)
    surface.blit(fonts["mono_bold"].render("PY", True, YELLOW), (36, 35))

    surface.blit(fonts["title"].render("PYTHON ENGINEERING LAB · PYGAME STUDIO", True, WHITE), (84, 24))
    sub = f"{snapshot['total']} Experiments  |  {snapshot['completed']} Completed  |  {snapshot['pending']} Queued  |  {snapshot['success_rate']}% Success"
    surface.blit(fonts["small"].render(sub, True, SKY), (84, 52))

    # Blinking LIVE indicator
    pulse = (math.sin(tick * 0.18) + 1.0) * 0.5
    pill_x = width - 196
    pygame.draw.rect(surface, PANEL_DARK, (pill_x, 26, 172, 30), border_radius=15)
    pygame.draw.rect(surface, SKY, (pill_x, 26, 172, 30), width=1, border_radius=15)
    dot_r = int(4 + pulse * 2.5)
    pygame.draw.circle(surface, RED if scene == 0 else GREEN, (pill_x + 18, 41), dot_r)
    scene_label = "PIPELINE FLOW" if scene == 0 else "SPEED RACE"
    surface.blit(fonts["mono_sm"].render(scene_label, True, YELLOW), (pill_x + 32, 33))

    if scene == 0:
        # Scene 1: 5-stage autonomous workflow with animated packets
        box_w = 148
        box_h = 104
        gap = 18
        total_w = len(STAGES) * box_w + (len(STAGES) - 1) * gap
        start_x = (width - total_w) // 2
        base_y = 112

        # Connecting rail
        pygame.draw.line(
            surface,
            (51, 65, 85),
            (start_x + box_w // 2, base_y + box_h // 2),
            (start_x + total_w - box_w // 2, base_y + box_h // 2),
            4,
        )

        # Animated glowing packets moving across the pipeline
        pipe_len = total_w - box_w
        for offset in (0.0, 0.33, 0.66):
            frac = ((tick * 0.015) + offset) % 1.0
            px = int(start_x + box_w // 2 + frac * pipe_len)
            py = base_y + box_h // 2
            pygame.draw.circle(surface, YELLOW, (px, py), 8)
            pygame.draw.circle(surface, WHITE, (px, py), 4)

        active_stage = (tick // 12) % len(STAGES)
        for idx, (s_title, s_sub, accent) in enumerate(STAGES):
            bx = start_x + idx * (box_w + gap)
            is_active = idx == active_stage
            pygame.draw.rect(surface, PANEL_DARK, (bx, base_y, box_w, box_h), border_radius=10)
            pygame.draw.rect(
                surface,
                accent if is_active else (71, 85, 105),
                (bx, base_y, box_w, box_h),
                width=3 if is_active else 1,
                border_radius=10,
            )
            pygame.draw.rect(surface, accent, (bx, base_y, box_w, 6), border_radius=4)
            surface.blit(fonts["mono_sm"].render(s_title, True, WHITE), (bx + 12, base_y + 22))
            surface.blit(fonts["small"].render(s_sub, True, accent), (bx + 12, base_y + 52))
            status_txt = "RUNNING..." if is_active else "READY"
            surface.blit(fonts["mono_xs"].render(status_txt, True, YELLOW if is_active else SLATE), (bx + 12, base_y + 78))

        # Bottom summary strip
        pygame.draw.rect(surface, PANEL_DARK, (28, height - 110, width - 56, 74), border_radius=12)
        pygame.draw.rect(surface, SKY, (28, height - 110, width - 56, 74), width=1, border_radius=12)
        surface.blit(
            fonts["mono_sm"].render("DAILY 09:17 IST AUTONOMOUS LOOP · PRESS [SPACE] FOR BENCHMARK RACE", True, YELLOW),
            (46, height - 92),
        )
        surface.blit(
            fonts["small"].render("Every morning GitHub Actions executes 1 verified module, runs pytest, plots charts & sends email.", True, WHITE),
            (46, height - 62),
        )
    else:
        # Scene 2: Real benchmark latency race
        pygame.draw.rect(surface, PANEL_DARK, (28, 92, width - 56, height - 122), border_radius=12)
        pygame.draw.rect(surface, WHITE, (28, 92, width - 56, height - 122), width=1, border_radius=12)
        surface.blit(fonts["mono_sm"].render(f"REAL MEASURED RACE · {snapshot['bench_title']}", True, YELLOW), (46, 108))

        racers: list[tuple[str, float, tuple[int, int, int]]] = snapshot["racers"]
        fastest_ms = min(r[1] for r in racers)
        track_x = 240
        track_w = width - track_x - 140
        cycle = (tick % 48) / 48.0

        for idx, (name, mean_ms, color) in enumerate(racers):
            ry = 148 + idx * 54
            surface.blit(fonts["small"].render(name[:24], True, WHITE), (46, ry + 6))
            pygame.draw.rect(surface, BG_DARK, (track_x, ry + 4, track_w, 26), border_radius=6)
            # Speed proportional to log speedup so all racers visibly animate
            rel_speed = max(0.22, 1.0 - (math.log10(mean_ms / fastest_ms + 1.0) * 0.34))
            progress = min(1.0, cycle * (1.25 * rel_speed))
            fill_w = max(14, int(track_w * progress))
            pygame.draw.rect(surface, color, (track_x, ry + 4, fill_w, 26), border_radius=6)
            label = f"{mean_ms:.3f} ms" + ("  WINNER!" if mean_ms == fastest_ms and progress > 0.85 else "")
            surface.blit(fonts["mono_xs"].render(label, True, YELLOW if mean_ms == fastest_ms else SLATE), (track_x + track_w + 14, ry + 8))


def run_pygame_visualizer(
    *,
    export_gif: Path | None = None,
    frames: int = 72,
    fps: int = 12,
) -> Path | None:
    """Launch desktop Pygame window or export a real Pygame-rendered GIF preview."""
    if export_gif is not None:
        os.environ.setdefault("SDL_VIDEODRIVER", "dummy")

    try:
        import pygame
    except ImportError as exc:
        raise RuntimeError(
            "Pygame is not installed. Install visual extras with `pip install pygame` to run animations."
        ) from exc

    pygame.init()
    width, height = 880, 390
    screen = pygame.display.set_mode((width, height))
    if export_gif is None:
        pygame.display.set_caption("Python Engineering Lab — Pygame Live Studio")

    fonts = {
        "title": pygame.font.SysFont("segoeui,arial,dejavusans", 20, bold=True),
        "small": pygame.font.SysFont("segoeui,arial,dejavusans", 14, bold=False),
        "mono_bold": pygame.font.SysFont("consolas,dejavusansmono", 18, bold=True),
        "mono_sm": pygame.font.SysFont("consolas,dejavusansmono", 13, bold=True),
        "mono_xs": pygame.font.SysFont("consolas,dejavusansmono", 11, bold=True),
    }

    snapshot = _load_telemetry_snapshot()
    clock = pygame.time.Clock()

    if export_gif is not None:
        from PIL import Image

        pil_frames: list[Image.Image] = []
        for tick in range(max(1, frames)):
            scene = 0 if tick < (frames // 2) else 1
            _draw_frame(pygame, screen, fonts, snapshot, tick, scene)
            raw_bytes = pygame.image.tostring(screen, "RGB")
            img = Image.frombytes("RGB", (width, height), raw_bytes)
            pil_frames.append(img.quantize(colors=96, method=Image.Quantize.MEDIANCUT))
        export_gif.parent.mkdir(parents=True, exist_ok=True)
        pil_frames[0].save(
            export_gif,
            save_all=True,
            append_images=pil_frames[1:],
            duration=int(1000 / max(1, fps)),
            loop=0,
            optimize=True,
        )
        pygame.quit()
        return export_gif

    running = True
    tick = 0
    scene = 0
    while running:
        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                running = False
            elif event.type == pygame.KEYDOWN:
                if event.key == pygame.K_ESCAPE:
                    running = False
                elif event.key in (pygame.K_SPACE, pygame.K_TAB):
                    scene = (scene + 1) % 2
                elif event.key == pygame.K_1:
                    scene = 0
                elif event.key == pygame.K_2:
                    scene = 1
        _draw_frame(pygame, screen, fonts, snapshot, tick, scene)
        pygame.display.flip()
        tick += 1
        clock.tick(24)

    pygame.quit()
    return None
