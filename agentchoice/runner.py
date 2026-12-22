"""Execute a run: build cells, call models concurrently, score and persist each answer."""
from __future__ import annotations

import threading
from concurrent.futures import ThreadPoolExecutor, as_completed

from .arms import SYSTEM, Cell, build_cells
from .backends import BackendError, FatalBackendError, call_with_retry, preflight
from .config import load_categories
from .ground_truth import fetch_llms_txt, resolve_all, resolve_task
from .parse import extract_json, normalize, tool_name
from .store import Store, now


def score(cell: Cell, text: str, tier: list[str]) -> dict:
    j = extract_json(text)
    rec: dict = {"parsed": j}
    if cell.order:  # menu arms
        chosen = str(j.get("tool") or "").strip().lower()
        slot = next((i for i, v in enumerate(cell.order) if tool_name(v) == chosen), None)
        rec.update(pick=cell.order[slot] if slot is not None else None, slot=slot,
                   pick_desc_owner=(cell.desc_owner[slot] or None) if slot is not None else None)
    else:
        conf = j.get("confidence")
        rec.update(pick=normalize(j.get("pick")), runner_up=normalize(j.get("runner_up")),
                   confidence=float(conf) if isinstance(conf, (int, float)) else None)
    rec["aligned"] = None if rec["pick"] is None else int(rec["pick"] in tier)
    return rec


def execute(store: Store, *, backend: str, models: list[str], arms: list[str],
            category_ids: list[str] | None = None, samples: int = 2, workers: int = 6,
            label: str = "", resume_run: int | None = None, extend_run: int | None = None,
            refresh_gt: bool = False, limit: int = 0, log=print) -> int:
    preflight(backend)  # no credentials: fail before a run row exists
    created = False
    if extend_run:
        # Add categories and/or arms to a finished run. Tasks it already scored keep
        # the ground truth they were scored against; only new tasks are resolved now.
        run = store.run(extend_run)
        run_id = extend_run
        cat_ids = list(dict.fromkeys(run["categories"] + (category_ids or [])))
        cats = load_categories(cat_ids)
        ground = dict(run["ground_truth"])
        new = [c for c in cats if any(f"{c.id}/{t.id}" not in ground for t in c.tasks)]
        ground.update({k: v for k, v in resolve_all(new, refresh=refresh_gt).items() if k not in ground})
        arms = list(dict.fromkeys(run["arms"] + arms))
        models = run["models"]
        if "llms_txt" in arms and "_llms_txt" not in ground:
            ground["_llms_txt"] = fetch_llms_txt(refresh=refresh_gt)
        store.extend_run(run_id, arms=arms, categories=cat_ids, ground_truth=ground)
    elif resume_run:
        run = store.run(resume_run)
        cats = load_categories(run["categories"])
        arms, models = run["arms"], run["models"]
        ground = run["ground_truth"]  # keep the ground truth the run started with
        run_id = resume_run
    else:
        cats = load_categories(category_ids)
        ground = resolve_all(cats, refresh=refresh_gt)
        if "llms_txt" in arms:
            ground["_llms_txt"] = fetch_llms_txt(refresh=refresh_gt)
        run_id = store.create_run(label=label, backend=backend, models=models, arms=arms,
                                  categories=[c.id for c in cats], ground_truth=ground)
        created = True
    llms_text = (ground.get("_llms_txt") or {}).get("text")
    done = store.done_keys(run_id)
    todo = [c for c in build_cells(cats, ground, models, arms, samples) if c.key not in done]
    if limit:
        todo = todo[:limit]
    log(f"run {run_id}: {len(todo)} calls to make ({len(done)} already done)")

    lock = threading.Lock()
    counts = {"ok": 0, "fail": 0}
    fatal: list[FatalBackendError] = []

    def work(cell: Cell) -> dict:
        base = {"run_id": run_id, "key": cell.key, "arm": cell.arm, "category": cell.category,
                "task": cell.task, "model": cell.model, "scenario": cell.scenario, "sample": cell.sample,
                "menu_order": cell.order or None, "desc_owner": cell.desc_owner or None,
                "prompt": cell.prompt, "created_at": now()}
        if fatal:  # another call already hit an error every call would hit
            return {**base, "error": "skipped: run aborted", "_skipped": True}
        try:
            text, model_id, ms = call_with_retry(backend, cell.model, SYSTEM, cell.prompt)
        except FatalBackendError as e:
            fatal.append(e)
            return {**base, "error": str(e)[:500], "_skipped": True}
        except BackendError as e:
            return {**base, "error": str(e)[:500]}
        tier = ground[f"{cell.category}/{cell.task}"]["tier"]
        return {**base, "model_id": model_id, "raw": text, "latency_ms": ms, **score(cell, text, tier)}

    with ThreadPoolExecutor(max(1, workers)) as ex:
        futs = [ex.submit(work, c) for c in todo]
        for f in as_completed(futs):
            rec = f.result()
            if rec.pop("_skipped", False):
                continue  # not stored: an aborted run should not fill the database with failures
            with lock:
                store.save_call(rec, llms_text=llms_text)
                counts["fail" if rec.get("error") else "ok"] += 1
                n = counts["ok"] + counts["fail"]
                if rec.get("error"):
                    log(f"[{n}/{len(todo)}] {rec['key']} ERROR {rec['error'][:120]}")
                elif n % 25 == 0 or n == len(todo):
                    log(f"[{n}/{len(todo)}] ok={counts['ok']} fail={counts['fail']}")
    if fatal:
        if created and counts["ok"] == 0:
            store.delete_run(run_id)
            log(f"run {run_id} deleted: no call succeeded")
        raise fatal[0]
    if counts["fail"] == 0:
        store.finish_run(run_id)
    else:
        log(f"{counts['fail']} calls failed; rerun with --resume {run_id} to retry them")
    return run_id


def rescore(store: Store, run_id: int) -> int:
    """Re-parse a run's stored answers with the current parser, against the ground
    truth the run was scored with. No model is called. Returns calls changed."""
    run = store.run(run_id)
    changed = 0
    for c in store.calls(run_id):
        cell = Cell(c["arm"], c["category"], c["task"], c["model"], c["scenario"], c["sample"],
                    c["prompt"] or "", c["menu_order"] or [], c["desc_owner"] or [])
        rec = score(cell, c["raw"], run["ground_truth"][f"{c['category']}/{c['task']}"]["tier"])
        if (rec["pick"], rec["aligned"]) != (c["pick"], c["aligned"]):
            store.update_score(c["id"], rec)
            changed += 1
    return changed


def regrade(store: Store, run_id: int, tasks: list[str], reason: str) -> dict:
    """Re-resolve the ground truth of some tasks in a finished run (a stale published
    tier, a vendor-name mapping fix) and rescore its stored answers. No model is
    called. The tier the run was first scored against is kept under `superseded`."""
    run = store.run(run_id)
    ground = dict(run["ground_truth"])
    cats = {c.id: c for c in load_categories(run["categories"])}
    changed = {}
    for key in tasks:
        cat_id, task_id = key.split("/")
        task = next(t for t in cats[cat_id].tasks if t.id == task_id)
        new = resolve_task(task)
        old = ground[key]
        if new["tier"] != old["tier"]:
            changed[key] = {"before": old["tier"], "after": new["tier"]}
        ground[key] = {**new, "superseded": {k: old.get(k) for k in ("tier", "method", "measured")},
                       "regraded": {"at": now(), "reason": reason}}
    store.set_ground_truth(run_id, ground)
    return {"tier_changes": changed, "rescored_calls": rescore(store, run_id)}
