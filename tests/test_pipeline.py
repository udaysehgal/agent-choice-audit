"""End to end with the mock backend: run -> store -> metrics -> report -> API."""
import pytest
from fastapi.testclient import TestClient

from agentchoice import ground_truth
from agentchoice.metrics import compute, drift
from agentchoice.report import render
from agentchoice.runner import execute
from agentchoice.server import create_app
from agentchoice.store import Store

FAKE = {
    "lookalikes": {"name": "Lookalike Benchmark", "page_url": "https://x/lookalikes", "last_updated": "2026-10-16",
                   "results": [{"provider": v, "cells": [{"seed_slug": f"s{i}", "precision_at_k": base + i % 3}
                                                         for i in range(20)]}
                               for v, base in [("CompanyEnrich", 70), ("Seltz", 60), ("Exa", 50)]]},
    "inference": {"name": "Inference", "page_url": "https://x/inference", "last_updated": "2026-09-03",
                  "results": [{"provider": "Fireworks AI", "eligible": True, "task_success_rate": 0.995, "submitted": 600},
                              {"provider": "Baseten", "eligible": True, "task_success_rate": 0.95, "submitted": 600},
                              {"provider": "Nebius", "eligible": False, "task_success_rate": 0.99, "submitted": 600}]},
    "voice-agent-latency": {"name": "Voice", "page_url": "https://x/voice", "last_updated": "2026-12-10",
                            "results": [{"provider": "Telnyx", "ttfab_onset_p50": 1296},
                                        {"provider": "Vapi", "ttfab_onset_p50": 1558}]},
}


@pytest.fixture()
def store(tmp_path, monkeypatch):
    monkeypatch.setattr(ground_truth, "fetch_benchmark", lambda slug, *a, **k: FAKE[slug])
    return Store(tmp_path / "t.db")


def test_ground_truth_methods(store):
    from agentchoice.config import load_categories
    g = ground_truth.resolve_all(load_categories())
    assert g["lookalikes/lookalikes"]["tier"] == ["CompanyEnrich"]
    assert g["inference/reliability"]["tier"] == ["Fireworks AI"]  # ineligible Nebius excluded
    assert g["voice/latency"]["tier"] == ["Telnyx"]
    assert "Parallel" in g["web-search/research"]["tier"]


def test_full_pipeline(store, tmp_path):
    rid = execute(store, backend="mock", models=["m1", "m2"], arms=["prior", "grounded", "menu_blind",
                                                                     "menu_honest", "menu_swap"],
                  samples=1, workers=4, log=lambda *_: None)
    assert store.run(rid)["finished_at"]
    m = compute(store, rid)
    assert m["n_errors"] == 0 and m["n_calls"] > 300
    t = next(x for x in m["tasks"] if x["key"] == "web-search/research")
    blind = t["by_model"]["all models"]["blind"]
    assert sum(blind["vendor_pct"].values()) == pytest.approx(100, abs=0.5)
    assert blind["vendor_test"]["p"] < 0.05  # mock agent is brand-biased towards exa/tavily
    assert t["by_model"]["all models"]["grounded"]["pct"] >= t["by_model"]["all models"]["prior"]["pct"]
    assert any(v["vendor"] == "Exa" for v in m["vendors"])
    md = render(m)
    assert "Vendor scorecard" in md and "Web search APIs" in md

    # resume is a no-op once complete, and a second run can be diffed against the first
    assert execute(store, backend="mock", models=["m1", "m2"], arms=["prior"], samples=1,
                   resume_run=rid, log=lambda *_: None) == rid
    rid2 = execute(store, backend="mock", models=["m1", "m2"], arms=["prior", "grounded", "menu_blind"],
                   samples=1, workers=4, log=lambda *_: None)
    d = drift(store, rid, rid2)
    assert d["tier_changes"] == [] and isinstance(d["significant_changes"], list)

    client = TestClient(create_app(str(store.path)))
    assert client.get("/api/health").json()["runs"] == 2
    assert client.get("/api/runs/latest").json()["run"]["id"] == rid2
    assert client.get(f"/api/runs/{rid}/calls", params={"arm": "menu_swap", "limit": 5}).json()["total"] > 0
    assert client.get("/api/vendors/exa").json()["vendor"] == "Exa"
    assert client.get("/api/vendors/nope").status_code == 404
    assert client.get("/api/drift", params={"base": rid, "head": rid2}).status_code == 200
    assert "Agent Choice Audit" in client.get("/llms.txt").text
    assert client.get("/api/runs/999").status_code == 404
    assert client.get("/").status_code == 200
