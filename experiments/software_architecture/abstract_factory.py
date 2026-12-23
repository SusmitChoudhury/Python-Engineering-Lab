"""Abstract Factory creating consistent themed UI widget families."""

from __future__ import annotations

from dataclasses import dataclass
from typing import Protocol

from experiments._base import build_result, emit_json

EXPERIMENT_META = {
    "id": "SA-002",
    "title": "Abstract Factory Theme Builder",
    "category": "software_architecture",
    "problem_statement": (
        "Guarantee that related UI widgets (buttons and badges) share a coherent visual "
        "theme without coupling client rendering code to concrete theme classes."
    ),
    "explanation": (
        "A Protocol defines the WidgetFactory contract returning Button and Badge value "
        "objects. Concrete LightThemeFactory and DarkThemeFactory implementations enforce "
        "matching palette tokens across every widget created through a factory instance."
    ),
    "time_complexity": "O(1) per widget construction",
    "space_complexity": "O(1) per widget dataclass",
    "applications": [
        "Cross-platform UI kits and light/dark design-system themes",
        "Swappable cloud-provider client factories (AWS/GCP/local stubs)",
        "Coordinated test-fixture builders guaranteeing valid object families",
    ],
    "limitations": [
        "Adding a new widget product type requires updating every factory implementation.",
        "Excessive factory layers can obscure simple single-product instantiation.",
    ],
    "example_input": "build_toolbar(DarkThemeFactory(), 'Deploy', 'v2.1')",
    "example_output": "button bg='#0f172a', badge bg='#1e293b'",
}


@dataclass(frozen=True, slots=True)
class WidgetSpec:
    kind: str
    label: str
    background: str
    foreground: str


class WidgetFactory(Protocol):
    theme_name: str

    def create_button(self, label: str) -> WidgetSpec: ...
    def create_badge(self, label: str) -> WidgetSpec: ...


class LightThemeFactory:
    theme_name = "light"

    def create_button(self, label: str) -> WidgetSpec:
        return WidgetSpec("button", label, "#ffffff", "#0f172a")

    def create_badge(self, label: str) -> WidgetSpec:
        return WidgetSpec("badge", label, "#e2e8f0", "#1e293b")


class DarkThemeFactory:
    theme_name = "dark"

    def create_button(self, label: str) -> WidgetSpec:
        return WidgetSpec("button", label, "#0f172a", "#f8fafc")

    def create_badge(self, label: str) -> WidgetSpec:
        return WidgetSpec("badge", label, "#1e293b", "#cbd5e1")


def build_toolbar(factory: WidgetFactory, action: str, version: str) -> dict[str, dict[str, str]]:
    btn = factory.create_button(action)
    badge = factory.create_badge(version)
    return {
        "theme": {"name": factory.theme_name},
        "button": {"label": btn.label, "bg": btn.background, "fg": btn.foreground},
        "badge": {"label": badge.label, "bg": badge.background, "fg": badge.foreground},
    }


def run_experiment() -> dict:
    light = build_toolbar(LightThemeFactory(), "Deploy", "v2.1")
    dark = build_toolbar(DarkThemeFactory(), "Deploy", "v2.1")

    return build_result(
        task_id="SA-002",
        title=EXPERIMENT_META["title"],
        parameters={"action": "Deploy", "version": "v2.1"},
        metrics={
            "light_toolbar": light,
            "dark_toolbar": dark,
            "themes_distinct": light["button"]["bg"] != dark["button"]["bg"],
        },
        observations=[
            "Client code build_toolbar depended only on the WidgetFactory Protocol.",
            "Every widget in a toolbar inherited coherent palette tokens from one factory.",
        ],
        limitations=list(EXPERIMENT_META["limitations"]),
    )


if __name__ == "__main__":
    emit_json(run_experiment())
