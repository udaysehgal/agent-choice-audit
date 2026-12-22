"""End to end with the mock backend: run -> store -> metrics -> report -> API."""
import pytest
from fastapi.testclient import TestClient

from agentchoice import backends, ground_truth, runner
from agentchoice.backends import FatalBackendError
from agentchoice.metrics import compute, drift
from agentchoice.report import render
from agentchoice.runner import execute
from agentchoice.server import create_app
from agentchoice.store import LLMS_MARK, Store

FAKE = {
    "lookalikes": {"name": "Lookalike Benchmark", "page_url": "https://x/lookalikes", "last_updated": "2026-10-16",
                   # setup-named rows, as the board has used since 2026-12-17
                   "results": [{"provider": v, "avg_precision_at_k": base + 1,
                                "cells": [{"seed_slug": f"s{i}", "precision_at_k": base + i % 3} for i in range(20)]}
                               for v, base in [("CompanyEnrich", 70), ("Exa Agent", 69.5), ("Exa Search", 40),
                                               ("Seltz Search (Companies, Pro)", 60)]]},
    "company-enrichment": {"providers": [
        {"provider_name": "Firecrawl Agent", "avg_correct_field_yield_pct": 95.9, "total_cases": 873},
        {"provider_name": "Parallel Task (Core)", "avg_correct_field_yield_pct": 95.0, "total_cases": 873},
        {"provider_name": "Parallel Task (Pro)", "avg_correct_field_yield_pct": 94.0, "total_cases": 873},
        {"provider_name": "People Data Labs Enrichment", "avg_correct_field_yield_pct": 80.0, "total_cases": 873}]},
    "inference": {"name": "Inference", "page_url": "https://x/inference", "last_updated": "2026-09-03",
                  "results": [{"provider": "Fireworks AI", "eligible": True, "task_success_rate": 0.995, "submitted": 600},
                              {"provider": "Baseten", "eligible": True, "task_success_rate": 0.95, "submitted": 600},
                              {"provider": "Nebius", "eligible": False, "task_success_rate": 0.99, "submitted": 600}]},
    "voice-agent-latency": {"name": "Voice", "page_url": "https://x/voice", "last_updated": "2026-12-10",
                            "results": [{"provider": "Telnyx", "ttfab_onset_p50": 1296},
                                        {"provider": "Vapi", "ttfab_onset_p50": 1558}]},
    # nested rows, and one vendor measured in two setups
    "company-funding": {"name": "Funding", "page_url": "https://x/funding", "last_updated": "2026-09-15",
                        "boards": {"enrichment": {"results": [
                            {"provider": "Firecrawl", "provider_slug": "firecrawl", "correct_stage_count": 277,
                             "eligible_stage_cases": 300},
                            {"provider": "Firecrawl", "provider_slug": "firecrawl-spark-2", "correct_stage_count": 200,
                             "eligible_stage_cases": 300},
                            {"provider": "Exa instant", "provider_slug": "exa-instant", "correct_stage_count": 270,
                             "eligible_stage_cases": 300},
                            {"provider": "Exa", "provider_slug": "exa", "correct_stage_count": 150,
                             "eligible_stage_cases": 219},
                            {"provider": "ZoomInfo", "provider_slug": "zoominfo", "correct_stage_count": 101,
                             "eligible_stage_cases": 219}]}}},
}
LLMS = {"text": "# Openbenchmarks\n- Parallel and Exa are tied for multi-hop research.", "snapshot": "x",
        "sha256": "0", "chars": 60}


@pytest.fixture()
def store(tmp_path, monkeypatch):
    monkeypatch.setattr(ground_truth, "fetch_benchmark", lambda slug, *a, **k: FAKE[slug])
    monkeypatch.setattr(runner, "fetch_llms_txt", lambda *a, **k: LLMS)
    return Store(tmp_path / "t.db")


def test_ground_truth_methods(store):
    from agentchoice.config import load_categories
    g = ground_truth.resolve_all(load_categories())
    # setups merge into vendors: Exa is scored on Exa Agent, its best setup
    look = g["lookalikes/lookalikes"]
    assert look["tier"] == ["CompanyEnrich"]
    assert set(dict(look["board"])) == {"CompanyEnrich", "Exa", "Seltz"}
    assert dict(look["board"])["Exa"] == pytest.approx(70.45)  # mean of Exa Agent's cells
    enrich = g["company-enrichment/firmographics"]
    assert enrich["tier"] == ["Firecrawl", "Parallel"]   # 95.9 vs 95.0 on 873 is not separable
    assert dict(enrich["board"])["Parallel"] == pytest.approx(95.0)  # best of Parallel's setups
    assert g["inference/reliability"]["tier"] == ["Fireworks AI"]  # ineligible Nebius excluded
    assert g["voice/latency"]["tier"] == ["Telnyx"]
    assert "Parallel" in g["web-search/research"]["tier"]
    funding = g["company-funding/funding-stage"]
    assert funding["tier"] == ["Firecrawl", "Exa"]          # Exa instant merged into Exa
    assert dict(funding["board"])["Firecrawl"] == pytest.approx(277 / 3)  # best setup kept


def test_extend_adds_categories_and_arms_without_rescoring(store):
    rid = execute(store, backend="mock", models=["m1"], arms=["prior", "grounded"],
                  category_ids=["voice"], samples=1, log=lambda *_: None)
    before = store.run(rid)["ground_truth"]["voice/latency"]
    n_before = len(store.calls(rid))
    assert execute(store, backend="mock", models=["ignored"], arms=["llms_txt"],
                   category_ids=["company-funding"], samples=1, extend_run=rid, log=lambda *_: None) == rid
    run = store.run(rid)
    assert run["ground_truth"]["voice/latency"] == before
    assert run["categories"] == ["voice", "company-funding"]
    assert run["arms"] == ["prior", "grounded", "llms_txt"]
    assert run["ground_truth"]["_llms_txt"]["sha256"] == "0" and run["finished_at"]
    calls = store.calls(rid)
    new = {(c["arm"], c["category"]) for c in calls[n_before:]}
    # the new arm runs on the old category, and the old arms on the new one, all on the run's models
    assert {("llms_txt", "voice"), ("prior", "company-funding"), ("llms_txt", "company-funding")} <= new
    assert {c["model"] for c in calls} == {"m1"}
    lt = [c for c in calls if c["arm"] == "llms_txt"]
    assert all("openbenchmarks.com/llms.txt" in c["prompt"] for c in lt)
    m = compute(store, rid)
    t = next(x for x in m["tasks"] if x["key"] == "company-funding/funding-stage")
    assert t["by_model"]["all models"]["llms_txt"]["n"] == len([c for c in lt if c["category"] == "company-funding"])
    assert "llms.txt aligned" in render(m)


def test_resume_keeps_the_runs_own_arms(store):
    rid = execute(store, backend="mock", models=["m1"], arms=["prior"], category_ids=["voice"],
                  samples=1, log=lambda *_: None)
    n = len(store.calls(rid))
    execute(store, backend="mock", models=["m1"], arms=["prior", "llms_txt"], samples=1,
            resume_run=rid, log=lambda *_: None)
    assert len(store.calls(rid)) == n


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


def test_llms_txt_prompt_is_stored_by_reference(store):
    rid = execute(store, backend="mock", models=["m1"], arms=["llms_txt"], category_ids=["voice"],
                  samples=1, log=lambda *_: None)
    raw = store.db.execute("SELECT prompt FROM calls WHERE run_id=? AND arm='llms_txt'", (rid,)).fetchall()
    assert raw and all(LLMS["text"] not in r["prompt"] and LLMS_MARK in r["prompt"] for r in raw)
    # read back through the store, the prompt is exactly what the model saw
    assert all(LLMS["text"] in c["prompt"] and LLMS_MARK not in c["prompt"] for c in store.calls(rid))


def test_prune_drops_failed_runs_and_compacts_old_prompts(store):
    good = execute(store, backend="mock", models=["m1"], arms=["llms_txt"], category_ids=["voice"],
                   samples=1, log=lambda *_: None)
    # an old-style row holding the full text, and a run where every call failed
    store.db.execute("UPDATE calls SET prompt=replace(prompt, ?, ?) WHERE run_id=?", (LLMS_MARK, LLMS["text"], good))
    bad = store.create_run(label="all failed", backend="openai", models=["x"], arms=["prior"],
                           categories=["voice"], ground_truth={})
    store.save_call({"run_id": bad, "key": "k", "arm": "prior", "category": "voice", "task": "latency",
                     "model": "x", "error": "HTTP 401"})
    out = store.prune()
    assert out["deleted_runs"] == [bad] and out["compacted_prompts"] > 0
    assert store.run(bad) is None and store.run(good)
    assert all(LLMS["text"] in c["prompt"] for c in store.calls(good))


def test_missing_key_fails_before_a_run_exists(store, monkeypatch):
    monkeypatch.setenv("OPENAI_API_KEY", "")
    with pytest.raises(FatalBackendError, match="OPENAI_API_KEY"):
        execute(store, backend="openai", models=["m1"], arms=["prior"], category_ids=["voice"],
                samples=1, log=lambda *_: None)
    assert store.runs() == []


def test_rejected_key_aborts_and_leaves_no_run(store, monkeypatch):
    calls = []

    def reject(model, system, prompt):
        calls.append(model)
        raise FatalBackendError("HTTP 401: no key")

    monkeypatch.setitem(backends.BACKENDS, "mock", reject)
    with pytest.raises(FatalBackendError):
        execute(store, backend="mock", models=["m1"], arms=["prior", "grounded"], samples=1, workers=1,
                log=lambda *_: None)
    assert store.runs() == []
    assert len(calls) == 1  # stopped at the first rejection: no retries, no further calls


def test_regrade_rescores_against_a_corrected_tier(store):
    rid = execute(store, backend="mock", models=["m1"], arms=["prior", "grounded"], category_ids=["voice"],
                  samples=1, log=lambda *_: None)
    gt = store.run(rid)["ground_truth"]
    gt["voice/latency"]["tier"] = ["Vapi"]  # a stale hand-copied tier
    store.set_ground_truth(rid, gt)
    runner.rescore(store, rid)
    out = runner.regrade(store, rid, ["voice/latency"], reason="test")
    assert out["tier_changes"] == {"voice/latency": {"before": ["Vapi"], "after": ["Telnyx"]}}
    g = store.run(rid)["ground_truth"]["voice/latency"]
    assert g["superseded"]["tier"] == ["Vapi"] and g["regraded"]["reason"] == "test"
    assert all(c["aligned"] == int(c["pick"] == "Telnyx") for c in store.calls(rid) if c["pick"])
