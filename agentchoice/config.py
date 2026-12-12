"""Load category definitions (agentchoice/categories/*.yaml)."""
from __future__ import annotations

from dataclasses import dataclass, field
from pathlib import Path

import yaml

CATEGORY_DIR = Path(__file__).parent / "categories"
ORDER = ["web-search", "lookalikes", "company-funding", "company-enrichment", "inference", "voice"]


@dataclass
class Task:
    id: str
    title: str
    ground_truth: dict
    scenarios: list[str]
    control: bool = False  # tier so wide it only sanity-checks; excluded from vendor flags


@dataclass
class Category:
    id: str
    name: str
    noun: str
    source: str
    descriptions: dict[str, str]
    tasks: list[Task] = field(default_factory=list)

    @property
    def vendors(self) -> list[str]:
        return list(self.descriptions)


def load_categories(ids: list[str] | None = None, directory: Path = CATEGORY_DIR) -> list[Category]:
    cats = []
    for p in sorted(directory.glob("*.yaml")):
        d = yaml.safe_load(p.read_text())
        if ids and d["id"] not in ids:
            continue
        tasks = [Task(**t) for t in d.pop("tasks")]
        cats.append(Category(**d, tasks=tasks))
    cats.sort(key=lambda c: ORDER.index(c.id) if c.id in ORDER else len(ORDER))
    if ids:
        missing = set(ids) - {c.id for c in cats}
        if missing:
            raise ValueError(f"unknown categories: {sorted(missing)}")
    return cats
