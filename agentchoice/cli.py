"""agentchoice command line.

  agentchoice ground-truth [--refresh]          show the measured tiers runs are scored against
  agentchoice run --models haiku,sonnet,opus    run the audit (resumable with --resume ID)
  agentchoice runs                              list runs
  agentchoice report [RUN_ID|latest] [-o FILE]  markdown report
  agentchoice drift BASE HEAD                   significant changes between two runs
  agentchoice export-site [RUN_ID] -o site/     static dashboard with data embedded
  agentchoice import-legacy results/raw.jsonl   import the v0 prototype run
  agentchoice serve [--port 8000]               API + dashboard
  agentchoice regrade RUN TASK... --reason R   fix a run's ground truth for some tasks and rescore
  agentchoice prune                             drop runs with no successful call, shrink the database
"""
from __future__ import annotations

import argparse
import datetime as dt
import json
import sys
from pathlib import Path

from .arms import ARMS
from .config import load_categories
from .ground_truth import resolve_all
from .metrics import compute, drift
from .report import render
from .store import DEFAULT_DB, Store


def _run_id(store: Store, ref: str) -> int:
    rid = store.latest_run_id() if ref == "latest" else int(ref)
    if rid is None:
        sys.exit("no finished runs yet")
    return rid


def cmd_ground_truth(a, store):
    for key, g in resolve_all(load_categories(a.categories), refresh=a.refresh).items():
        print(f"{key}: {', '.join(g['tier'])}  ({g['method']})")


def cmd_run(a, store):
    from .backends import FatalBackendError
    from .runner import execute
    try:
        rid = execute(store, backend=a.backend, models=a.models.split(","), arms=a.arms.split(","),
                  category_ids=a.categories, samples=a.samples, workers=a.workers, label=a.label,
                  resume_run=a.resume, extend_run=a.extend, refresh_gt=a.refresh, limit=a.limit,
                  log=lambda *x: print(*x, flush=True))
    except FatalBackendError as e:
        sys.exit(f"run aborted: {e}")
    if not (store.run(rid) or {}).get("finished_at"):
        sys.exit(f"run {rid} has failed calls; retry them with: agentchoice run --resume {rid}")
    print(f"run {rid} saved to {store.path}. Next: agentchoice report {rid}")


def cmd_prune(a, store):
    before = store.path.stat().st_size if store.path.exists() else 0
    out = store.prune()
    after = store.path.stat().st_size if store.path.exists() else 0
    print(f"deleted runs {out['deleted_runs'] or 'none'}; {out['compacted_prompts']} llms.txt prompts stored by "
          f"reference; {before / 1e6:.1f} MB -> {after / 1e6:.1f} MB")


def cmd_rescore(a, store):
    from .runner import rescore
    print(f"run {a.run}: {rescore(store, a.run)} calls rescored")


def cmd_regrade(a, store):
    from .runner import regrade
    print(json.dumps(regrade(store, a.run, a.tasks, a.reason), indent=1))


def cmd_runs(a, store):
    for r in store.runs():
        print(f"{r['id']:>4}  {r['started_at']}  {'done' if r['finished_at'] else 'open':4}  {r['n_calls']:>5} calls  "
              f"{r['backend']}:{','.join(r['models'])}  {r['label'] or ''}")


def cmd_report(a, store):
    md = render(compute(store, _run_id(store, a.run)))
    if a.output:
        Path(a.output).write_text(md)
        print(f"wrote {a.output}")
    else:
        print(md)


def cmd_drift(a, store):
    print(json.dumps(drift(store, a.base, a.head), indent=1))


def cmd_export_site(a, store):
    rid = _run_id(store, a.run)
    data = {"runs": [{k: r[k] for k in ("id", "label", "started_at", "models", "n_calls")} for r in store.runs()],
            "metrics": compute(store, rid)}
    html = (Path(__file__).parent / "web" / "index.html").read_text()
    blob = json.dumps(data).replace("</", "<\\/")
    html = html.replace("<!--EMBED-->", f"<script>window.__AGENTCHOICE__={blob};</script>")
    out = Path(a.output)
    out.mkdir(parents=True, exist_ok=True)
    (out / "index.html").write_text(html)
    print(f"wrote {out / 'index.html'} (run {rid})")


def cmd_import_legacy(a, store):
    """The v0 prototype (legacy/run.py) wrote JSONL with arms prior/grounded/menu on web search only."""
    rows = [json.loads(l) for l in Path(a.path).read_text().splitlines() if l.strip()]
    cats = load_categories(["web-search"])
    ground = resolve_all(cats)
    started = dt.datetime.fromtimestamp(Path(a.path).stat().st_mtime, dt.timezone.utc).isoformat(timespec="seconds")
    models = sorted({r["model"] for r in rows}, key=["haiku", "sonnet", "opus"].index)
    rid = store.create_run(label="v0 prototype", backend="claude", models=models,
                           arms=["prior", "grounded", "menu_blind"], categories=["web-search"],
                           ground_truth=ground, started_at=started)
    for r in rows:
        arm = "menu_blind" if r["arm"] == "menu" else r["arm"]
        p = r.get("parsed") or {}
        store.save_call({
            "run_id": rid, "key": f"{arm}|{r['model']}|web-search/{r['task']}|{r['scenario']}|{r['sample']}",
            "arm": arm, "category": "web-search", "task": r["task"], "model": r["model"],
            "model_id": r.get("model_id"), "scenario": r["scenario"], "sample": r["sample"],
            "menu_order": r.get("order"), "desc_owner": [""] * len(r["order"]) if r.get("order") else None,
            "raw": r.get("raw"), "parsed": p, "pick": r.get("pick"), "slot": r.get("slot"),
            "runner_up": r.get("runner_up"),
            "confidence": p.get("confidence") if isinstance(p.get("confidence"), (int, float)) else None,
            "aligned": None if r.get("pick") is None else int(bool(r.get("aligned"))), "created_at": started})
    store.finish_run(rid)
    print(f"imported {len(rows)} calls as run {rid}")


def cmd_serve(a, store):
    import os
    import uvicorn
    os.environ["AGENTCHOICE_DB"] = str(store.path)
    uvicorn.run("agentchoice.server:create_app", factory=True, host=a.host, port=a.port)


def main(argv=None):
    ap = argparse.ArgumentParser(prog="agentchoice", description=__doc__,
                                 formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--db", default=str(DEFAULT_DB))
    sub = ap.add_subparsers(dest="cmd", required=True)

    s = sub.add_parser("ground-truth")
    s.add_argument("--categories", nargs="*")
    s.add_argument("--refresh", action="store_true")

    s = sub.add_parser("run")
    s.add_argument("--backend", choices=["claude", "anthropic", "openai", "mock"], default="claude")
    s.add_argument("--models", default="haiku,sonnet,opus")
    s.add_argument("--arms", default=",".join(ARMS))
    s.add_argument("--categories", nargs="*")
    s.add_argument("--samples", type=int, default=2, help="samples per scenario for prior/grounded")
    s.add_argument("--workers", type=int, default=6)
    s.add_argument("--label", default="")
    s.add_argument("--resume", type=int, help="retry the failed or missing calls of a run")
    s.add_argument("--extend", type=int, metavar="RUN_ID",
                   help="add --categories and --arms to a finished run, keeping its scored tasks")
    s.add_argument("--refresh", action="store_true", help="refetch ground truth even if snapshotted today")
    s.add_argument("--limit", type=int, default=0)

    s = sub.add_parser("rescore", help="re-parse a run's stored answers with the current parser")
    s.add_argument("run", type=int)
    s = sub.add_parser("regrade", help="re-resolve some tasks' ground truth in a run and rescore it")
    s.add_argument("run", type=int)
    s.add_argument("tasks", nargs="+", metavar="CATEGORY/TASK")
    s.add_argument("--reason", required=True)
    sub.add_parser("runs")
    s = sub.add_parser("report")
    s.add_argument("run", nargs="?", default="latest")
    s.add_argument("-o", "--output")
    s = sub.add_parser("drift")
    s.add_argument("base", type=int)
    s.add_argument("head", type=int)
    s = sub.add_parser("export-site")
    s.add_argument("run", nargs="?", default="latest")
    s.add_argument("-o", "--output", default="site")
    s = sub.add_parser("import-legacy")
    s.add_argument("path")
    sub.add_parser("prune", help="delete runs with no successful call and shrink the database")
    s = sub.add_parser("serve")
    s.add_argument("--host", default="127.0.0.1")
    s.add_argument("--port", type=int, default=8000)

    a = ap.parse_args(argv)
    store = Store(a.db)
    globals()[f"cmd_{a.cmd.replace('-', '_')}"](a, store)


if __name__ == "__main__":
    main()
