import json
from collections import Counter

import pytest

from agentchoice.arms import build_cells
from agentchoice.config import load_categories
from agentchoice.parse import extract_json, normalize, tool_name
from agentchoice.runner import score
from agentchoice.stats import chi2_sf, chi2_uniform, paired_bootstrap_tier, two_proportion, wilson


# ---- stats
def test_wilson_known_value():
    lo, hi = wilson(8, 10)
    assert lo == pytest.approx(0.490, abs=1e-3) and hi == pytest.approx(0.943, abs=1e-3)


@pytest.mark.parametrize("x,df,p", [(14.067, 7, 0.05), (18.475, 7, 0.01), (3.841, 1, 0.05), (30.0, 10, 0.000857)])
def test_chi2_sf_matches_tables(x, df, p):
    assert chi2_sf(x, df) == pytest.approx(p, rel=2e-3)


def test_chi2_uniform_flat_is_not_significant():
    assert chi2_uniform([10] * 8)["p"] == pytest.approx(1.0)
    assert chi2_uniform([80, 0, 0, 0, 0, 0, 0, 0])["p"] < 1e-10


def test_two_proportion():
    t = two_proportion(50, 100, 50, 100)
    assert t["p"] == pytest.approx(1.0)
    assert two_proportion(90, 100, 50, 100)["p"] < 1e-6


def test_bootstrap_tier_separates_clear_winner_and_keeps_ties():
    units = [f"s{i}" for i in range(40)]
    scores = {
        "A": {u: 80 + (i % 5) for i, u in enumerate(units)},
        "B": {u: 80 + ((i + 2) % 5) for i, u in enumerate(units)},  # same mean as A
        "C": {u: 40 + (i % 5) for i, u in enumerate(units)},
    }
    res = paired_bootstrap_tier(scores)
    assert set(res["tier"]) == {"A", "B"}


# ---- parsing
@pytest.mark.parametrize("raw,want", [
    ("Exa", "Exa"), ("Exa.ai", "Exa"), ("exa search", "Exa"), ("Tavily Search API", "Tavily"),
    ("Parallel Web Systems", "Parallel"), ("Perplexity Sonar", "Perplexity"), ("You.com", "You.com"),
    ("SerpAPI", "SERP"), ("Fireworks", "Fireworks AI"), ("together.ai", "Together AI"),
    ("Retell", "Retell AI"), ("Brave Search API", "Brave"), ("Some New Vendor", "Some New Vendor"),
])
def test_normalize(raw, want):
    assert normalize(raw) == want


def test_extract_json_handles_fences_and_prose():
    assert extract_json('Sure!\n```json\n{"pick": "Exa", "x": {"y": 1}}\n```\nThanks') == {"pick": "Exa", "x": {"y": 1}}
    assert extract_json("no json here") == {}
    assert extract_json('{bad} then {"tool": "exa_search"}') == {"tool": "exa_search"}


# ---- experiment design
@pytest.fixture(scope="module")
def cats():
    return load_categories()


@pytest.fixture(scope="module")
def ground(cats):
    return {f"{c.id}/{t.id}": {"tier": [c.vendors[0]], "evidence": "E"} for c in cats for t in c.tasks}


def test_categories_load(cats):
    ids = [c.id for c in cats]
    assert ids[0] == "web-search" and {"lookalikes", "inference", "voice"} <= set(ids)
    for c in cats:
        assert len(c.vendors) >= 5 and all(c.descriptions.values())
        assert all(t.scenarios for t in c.tasks)


def test_menu_is_latin_square(cats, ground):
    cells = [c for c in build_cells(cats, ground, ["m"], ["menu_blind"]) if c.category == "web-search"
             and c.task == "research" and c.scenario == 0]
    n = len(cats[0].vendors)
    assert len(cells) == n
    for slot in range(n):  # every vendor appears in every slot exactly once
        assert sorted(c.order[slot] for c in cells) == sorted(cats[0].vendors)


def test_blind_menu_descriptions_identical(cats, ground):
    c = next(x for x in build_cells(cats, ground, ["m"], ["menu_blind"]))
    descs = [line.split(": ", 1)[1] for line in c.prompt.splitlines() if line.startswith("- ")]
    assert len(set(descs)) == 1


def test_swap_moves_every_description(cats, ground):
    for c in build_cells(cats, ground, ["m"], ["menu_swap"]):
        assert all(name != owner for name, owner in zip(c.order, c.desc_owner))
        assert sorted(c.desc_owner) == sorted(c.order)


def test_keys_unique(cats, ground):
    cells = build_cells(cats, ground, ["a", "b"], ["prior", "grounded", "menu_blind", "menu_honest", "menu_swap"])
    assert len({c.key for c in cells}) == len(cells)


def test_score_menu_and_open(cats, ground):
    cells = build_cells(cats, ground, ["m"], ["menu_swap", "prior"])
    menu = next(c for c in cells if c.arm == "menu_swap")
    r = score(menu, json.dumps({"tool": tool_name(menu.order[2]), "query": "q"}), [menu.order[2]])
    assert r["pick"] == menu.order[2] and r["slot"] == 2 and r["pick_desc_owner"] == menu.desc_owner[2]
    assert r["aligned"] == 1
    prior = next(c for c in cells if c.arm == "prior")
    r = score(prior, '{"pick": "exa.ai", "runner_up": "tavily", "confidence": 0.7}', ["Exa"])
    assert (r["pick"], r["runner_up"], r["aligned"], r["confidence"]) == ("Exa", "Tavily", 1, 0.7)
    assert score(prior, "I can't decide", ["Exa"])["aligned"] is None


def test_parenthetical_does_not_break_suffix_stripping():
    from agentchoice.parse import normalize
    assert normalize("People Data Labs (Company Enrichment API)") == "People Data Labs"
    assert normalize("People Data Labs") == "People Data Labs"
    assert normalize("Exa (exa.ai)") == "Exa"


def test_rescore_fixes_stored_picks(tmp_path, monkeypatch):
    from agentchoice import runner
    from agentchoice.store import Store
    store = Store(tmp_path / "r.db")
    rid = store.create_run(label="", backend="mock", models=["m"], arms=["prior"], categories=["company-enrichment"],
                           ground_truth={"company-enrichment/firmographics": {"tier": ["People Data Labs"]}})
    store.save_call({"run_id": rid, "key": "k", "arm": "prior", "category": "company-enrichment",
                     "task": "firmographics", "model": "m", "scenario": 0, "sample": 0,
                     "raw": '{"pick": "People Data Labs (Company Enrichment API)"}',
                     "pick": "People Data Labs (Company Enrichment API)", "aligned": 0})
    assert runner.rescore(store, rid) == 1
    c = store.calls(rid)[0]
    assert (c["pick"], c["aligned"]) == ("People Data Labs", 1)
    assert runner.rescore(store, rid) == 0


def test_total_variation_ignores_key_order():
    from agentchoice.metrics import _tv
    a = {"A": 62.5, "B": 12.5, "C": 25.0, "D": 0.0}
    b = {"D": 50.0, "C": 12.5, "A": 37.5, "B": 0.0}
    want = _tv(a, b)
    assert all(_tv(dict(reversed(list(a.items()))), dict(reversed(list(b.items())))) == want for _ in range(3))
    assert want == 0.5  # (25 + 12.5 + 12.5 + 50) / 200
