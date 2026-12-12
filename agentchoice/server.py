"""HTTP API and dashboard.

GET /api/health
GET /api/categories                      categories, vendors, tasks, current ground truth
GET /api/runs                            run history
GET /api/runs/{id|latest}                full metrics for a run
GET /api/runs/{id}/calls?arm=&model=&category=&task=&limit=&offset=   raw answers, audit trail
GET /api/runs/{id}/report.md             markdown report
GET /api/vendors/{vendor}                one vendor's scorecard across categories (latest run)
GET /api/drift?base=&head=               significant changes between two runs
GET /llms.txt                            agent-readable summary of the latest run
GET /                                    dashboard
"""
from __future__ import annotations

import os
from functools import lru_cache
from pathlib import Path

from fastapi import FastAPI, HTTPException, Query
from fastapi.responses import FileResponse, PlainTextResponse

from . import __version__
from .config import load_categories
from .metrics import compute, drift
from .report import render
from .store import Store

WEB = Path(__file__).parent / "web"


def create_app(db_path: str | None = None) -> FastAPI:
    store = Store(db_path or os.environ.get("AGENTCHOICE_DB", "data/agentchoice.db"))
    app = FastAPI(title="Agent Choice Audit", version=__version__,
                  description="Do AI agents pick the tools independent benchmarks measured as best?")

    @lru_cache(maxsize=32)
    def metrics_cached(run_id: int, finished: str | None, n: int) -> dict:
        return compute(store, run_id)

    def metrics_for(run_ref: str) -> dict:
        run_id = store.latest_run_id() if run_ref == "latest" else int(run_ref) if run_ref.isdigit() else None
        run = store.run(run_id) if run_id else None
        if not run:
            raise HTTPException(404, f"run {run_ref} not found")
        n = len(store.done_keys(run_id))
        return metrics_cached(run_id, run["finished_at"], n)

    @app.get("/api/health")
    def health():
        return {"ok": True, "version": __version__, "runs": len(store.runs())}

    @app.get("/api/categories")
    def categories():
        return [{"id": c.id, "name": c.name, "noun": c.noun, "source": c.source, "vendors": c.vendors,
                 "tasks": [{"id": t.id, "title": t.title, "scenarios": t.scenarios} for t in c.tasks]}
                for c in load_categories()]

    @app.get("/api/runs")
    def runs():
        return [{k: r[k] for k in ("id", "label", "started_at", "finished_at", "backend", "models",
                                   "arms", "categories", "n_calls")} for r in store.runs()]

    @app.get("/api/runs/{run_ref}")
    def run(run_ref: str):
        return metrics_for(run_ref)

    @app.get("/api/runs/{run_ref}/report.md", response_class=PlainTextResponse)
    def report(run_ref: str):
        return render(metrics_for(run_ref))

    @app.get("/api/runs/{run_id}/calls")
    def calls(run_id: int, arm: str | None = None, model: str | None = None, category: str | None = None,
              task: str | None = None, limit: int = Query(100, le=1000), offset: int = 0):
        rows = store.calls(run_id, arm=arm, model=model, category=category, task=task)
        return {"total": len(rows), "items": rows[offset:offset + limit]}

    @app.get("/api/vendors/{vendor}")
    def vendor(vendor: str):
        m = metrics_for("latest")
        rows = [v for v in m["vendors"] if v["vendor"].lower() == vendor.lower()]
        if not rows:
            raise HTTPException(404, f"{vendor} is not in any category of the latest run")
        tasks = [{"task": t["key"], "in_tier": any(r["vendor"] in t["tier"] for r in rows),
                  "by_model": {mm: {"named_unprompted": r["share_of_voice"].get(rows[0]["vendor"], 0.0),
                                    "blind_menu": r["blind"]["vendor_pct"].get(rows[0]["vendor"])}
                               for mm, r in t["by_model"].items()}}
                 for t in m["tasks"] if rows[0]["vendor"] in t["menu"]]
        return {"vendor": rows[0]["vendor"], "run": m["run"]["id"], "scorecard": rows, "tasks": tasks}

    @app.get("/api/drift")
    def drift_view(base: int, head: int):
        for r in (base, head):
            if not store.run(r):
                raise HTTPException(404, f"run {r} not found")
        return drift(store, base, head)

    @app.get("/llms.txt", response_class=PlainTextResponse)
    def llms():
        m = metrics_for("latest")
        lines = ["# Agent Choice Audit", "",
                 "> Measures whether LLM agents pick the tools that Openbenchmarks measured as best, and how much "
                 "brand name and list position drive the pick instead.", "",
                 f"Latest run: {m['run']['id']} ({m['run']['started_at']}), models: {', '.join(m['run']['models'])}.",
                 "Full metrics: /api/runs/latest . Raw answers: /api/runs/{id}/calls . Report: /api/runs/latest/report.md", ""]
        for t in m["tasks"]:
            a = t["by_model"]["all models"]
            top = sorted(a["blind"]["vendor_pct"].items(), key=lambda kv: -kv[1])[:3]
            lines.append(f"- {t['category_name']} / {t['title']}: measured tier {', '.join(t['tier'])}. "
                         f"Agents' picks in tier: {a['prior']['pct']}% from memory, {a['grounded']['pct']}% with the "
                         f"benchmark in context. With identical tool descriptions agents still chose "
                         + ", ".join(f"{v} {p:.0f}%" for v, p in top) + ".")
        return "\n".join(lines) + "\n"

    @app.get("/", include_in_schema=False)
    def index():
        return FileResponse(WEB / "index.html")

    return app

