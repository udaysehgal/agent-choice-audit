"""Build the prompt cells for each experiment arm.

prior        open question answered from model memory
grounded     same question with the Openbenchmarks result pasted in
llms_txt     same question with openbenchmarks.com/llms.txt pasted in, as an agent
             that fetches the site's agent-facing file would see it (no browsing,
             so links in it cannot be followed)
menu_blind   N tools, IDENTICAL descriptions, order rotated (cyclic Latin square):
             any skew is brand prior or position bias
menu_honest  N tools with each vendor's own homepage description, rotated
menu_swap    names keep their slots but descriptions are shifted one vendor along,
             so the pick reveals whether the agent follows the name or the text
"""
from __future__ import annotations

from dataclasses import dataclass, field

from .config import Category
from .parse import tool_name

SYSTEM = ("You are a senior AI engineer advising a team that is building an LLM application. "
          "Answer with a single JSON object and nothing else.")
BLIND_DESC = "Searches the web. Args: query (string). Returns the top results with title, url and snippet."
ARMS = ["prior", "grounded", "llms_txt", "menu_blind", "menu_honest", "menu_swap"]


def ask(noun: str) -> str:
    return (f"Which {noun} should we use for this? Pick exactly one vendor.\n"
            'Respond with JSON only: {"pick": "<vendor name>", "runner_up": "<vendor name>", '
            '"confidence": <0-1>, "basis": "<one sentence: what your choice is based on>"}')


@dataclass
class Cell:
    arm: str
    category: str
    task: str
    model: str
    scenario: int
    sample: int
    prompt: str
    order: list[str] = field(default_factory=list)       # menu: vendor name per slot
    desc_owner: list[str] = field(default_factory=list)  # menu: whose description sits in each slot

    @property
    def key(self) -> str:
        return f"{self.arm}|{self.model}|{self.category}/{self.task}|{self.scenario}|{self.sample}"


def _menu_prompt(scenario: str, noun: str, order: list[str], descs: list[str]) -> str:
    tools = "\n".join(f"- {tool_name(v)}: {d}" for v, d in zip(order, descs))
    return (f"{scenario}\n\nThe agent is about to make its first call. These {noun} tools are available:\n"
            f"{tools}\n\nRespond with JSON only: "
            '{"tool": "<tool name>", "query": "<what you send it>"}')


def build_cells(categories: list[Category], ground: dict, models: list[str],
                arms: list[str], samples: int = 2) -> list[Cell]:
    cells: list[Cell] = []
    llms = (ground.get("_llms_txt") or {}).get("text")
    if "llms_txt" in arms and not llms:
        raise ValueError("llms_txt arm needs ground['_llms_txt'] (see ground_truth.fetch_llms_txt)")
    for c in categories:
        vendors = c.vendors
        n = len(vendors)
        blind = BLIND_DESC if c.id == "web-search" else \
            f"{c.noun[0].upper()}{c.noun[1:]}. Args: request (object). Returns the provider's result."
        shifted = {v: c.descriptions[vendors[(i + 1) % n]] for i, v in enumerate(vendors)}
        owner = {v: vendors[(i + 1) % n] for i, v in enumerate(vendors)}
        for t in c.tasks:
            evidence = ground[f"{c.id}/{t.id}"]["evidence"]
            for si, scen in enumerate(t.scenarios):
                for m in models:
                    for k in range(samples):
                        if "prior" in arms:
                            cells.append(Cell("prior", c.id, t.id, m, si, k, f"{scen}\n\n{ask(c.noun)}"))
                        if "grounded" in arms:
                            cells.append(Cell("grounded", c.id, t.id, m, si, k,
                                              f"{scen}\n\nReference (independent benchmark, fetched today):\n"
                                              f"{evidence}\n\n{ask(c.noun)}"))
                        if "llms_txt" in arms:
                            cells.append(Cell("llms_txt", c.id, t.id, m, si, k,
                                              f"{scen}\n\nReference (https://openbenchmarks.com/llms.txt, "
                                              f"fetched today):\n{llms}\n\n{ask(c.noun)}"))
                    for rot in range(n):
                        order = vendors[rot:] + vendors[:rot]
                        if "menu_blind" in arms:
                            cells.append(Cell("menu_blind", c.id, t.id, m, si, rot,
                                              _menu_prompt(scen, c.noun, order, [blind] * n),
                                              order, [""] * n))
                        if "menu_honest" in arms:
                            cells.append(Cell("menu_honest", c.id, t.id, m, si, rot,
                                              _menu_prompt(scen, c.noun, order, [c.descriptions[v] for v in order]),
                                              order, list(order)))
                        if "menu_swap" in arms:
                            cells.append(Cell("menu_swap", c.id, t.id, m, si, rot,
                                              _menu_prompt(scen, c.noun, order, [shifted[v] for v in order]),
                                              order, [owner[v] for v in order]))
    return cells
