"""Resolve each task's measured top tier from Openbenchmarks.

static  - tier copied from a published leaderboard sentence (web search pages
          do not have a JSON endpoint yet)
ob_api  - pulled from https://openbenchmarks.com/api/benchmarks/<slug> (rows at
          `results_path`, default "results"; several setups of one vendor are
          merged into that vendor's best setup via `vendor_map`), then:
          paired_bootstrap: resample per-unit scores (e.g. per seed company)
          two_proportion:   z test of each provider's success rate vs the best
          top1:             only the reported #1 (no per-unit data published)
Raw API responses are snapshotted under data/snapshots/ so every run records
exactly which ground truth it was scored against.
"""
from __future__ import annotations

import datetime as dt
import hashlib
import json
import urllib.request
from pathlib import Path

from .config import Category, Task
from .stats import paired_bootstrap_tier, two_proportion

API = "https://openbenchmarks.com/api/benchmarks/{slug}"
LLMS_TXT = "https://openbenchmarks.com/llms.txt"
SNAP_DIR = Path("data/snapshots")


def _snapshot(url: str, name: str, suffix: str, refresh: bool, snap_dir: Path) -> tuple[str, Path]:
    """Today's copy of a URL under snap_dir; offline falls back to the newest one."""
    snap_dir.mkdir(parents=True, exist_ok=True)
    path = snap_dir / f"{name}-{dt.date.today().isoformat()}{suffix}"
    if path.exists() and not refresh:
        return path.read_text(), path
    req = urllib.request.Request(url, headers={"User-Agent": "agentchoice/0.1"})
    try:
        with urllib.request.urlopen(req, timeout=30) as r:
            text = r.read().decode()
    except OSError:
        old = sorted(snap_dir.glob(f"{name}-*{suffix}"))
        if not old:
            raise
        return old[-1].read_text(), old[-1]
    path.write_text(text)
    return text, path


def fetch_benchmark(slug: str, refresh: bool = False, snap_dir: Path = SNAP_DIR) -> dict:
    return json.loads(_snapshot(API.format(slug=slug), slug, ".json", refresh, snap_dir)[0])


def fetch_llms_txt(refresh: bool = False, snap_dir: Path = SNAP_DIR) -> dict:
    """Openbenchmarks' llms.txt, the file an agent reads to learn the site."""
    text, path = _snapshot(LLMS_TXT, "llms", ".txt", refresh, snap_dir)
    return {"text": text, "snapshot": str(path), "sha256": hashlib.sha256(text.encode()).hexdigest(),
            "chars": len(text)}


def _rows(data: dict, gt: dict) -> list[dict]:
    rows = data
    for part in gt.get("results_path", "results").split("."):
        rows = rows[part]
    rows = [r for r in rows if not gt.get("only_eligible") or r.get("eligible")]
    if gt.get("provider_field"):  # boards that name the vendor e.g. "provider_name"
        rows = [{**r, "provider": r[gt["provider_field"]]} for r in rows]
    if "vendor_map" not in gt:
        return rows
    # Several setups of one vendor (Exa, Exa instant, Exa agent): keep the vendor's
    # best setup, the way a team would configure it, under the vendor's name.
    higher = gt.get("direction", "higher") == "higher"
    best: dict[str, dict] = {}
    # Per-unit boards (paired bootstrap) keep the metric in each cell; `row_metric`
    # names the row-level average used to pick a vendor's best setup.
    val = (lambda r: r.get(gt["row_metric"])) if gt.get("row_metric") else (lambda r: _value(r, gt))
    for r in rows:
        vendor = gt["vendor_map"].get(r["provider"], r["provider"])
        if val(r) is None:
            continue
        cur = best.get(vendor)
        if cur is None or (val(r) > val(cur)) == higher:
            best[vendor] = {**r, "provider": vendor, "setup": r.get("provider_slug", r["provider"])}
    return list(best.values())


def _value(r: dict, gt: dict) -> float | None:
    """The metric as a fraction or raw value; from counts when `success_field` is set."""
    if gt.get("success_field"):
        n = r.get(gt["n_field"])
        return r[gt["success_field"]] / n if n else None
    v = r.get(gt["metric"])
    return v / gt["scale"] if v is not None and gt.get("scale") else v  # scale: 100 for a % metric


def _fmt(v: float) -> str:
    return f"{v:.1f}" if abs(v) < 100 else f"{v:.0f}"


def resolve_task(task: Task, refresh: bool = False, snap_dir: Path = SNAP_DIR) -> dict:
    gt = task.ground_truth
    if gt["type"] == "static":
        return {"tier": gt["tier"], "evidence": " ".join(gt["evidence"].split()),
                "source": gt["source"], "measured": gt.get("measured"), "method": "published tie set"}

    data = fetch_benchmark(gt["slug"], refresh, snap_dir)
    rows = _rows(data, gt)
    higher = gt.get("direction", "higher") == "higher"
    metric = gt["metric"]
    method = gt["method"]

    if method == "paired_bootstrap":
        scores = {r["provider"]: {c[gt["unit_field"]]: c[metric] for c in r.get("cells", [])
                                  if c.get(metric) is not None} for r in rows}
        res = paired_bootstrap_tier({v: s for v, s in scores.items() if s}, higher)
        tier, means = res["tier"], res["means"]
        n_units = max(len(s) for s in scores.values())
        how = f"paired bootstrap over {n_units} units, 95%"
    elif method == "two_proportion":
        means = {r["provider"]: _value(r, gt) for r in rows if _value(r, gt) is not None}
        best = max(means, key=lambda v: means[v] if higher else -means[v])
        nb = next(r[gt["n_field"]] for r in rows if r["provider"] == best)
        tier = [best]
        for r in rows:
            v = r["provider"]
            if v == best or v not in means:
                continue
            t = two_proportion(round(means[best] * nb), nb, round(means[v] * r[gt["n_field"]]), r[gt["n_field"]])
            if t["p"] is not None and t["p"] >= 0.05:
                tier.append(v)
        means = {k: 100 * v for k, v in means.items()}
        how = "two-proportion z test vs the best, p >= 0.05 counts as tied"
    elif method == "top1":
        means = {r["provider"]: r[metric] for r in rows if r.get(metric) is not None}
        tier = [min(means, key=means.get) if not higher else max(means, key=means.get)]
        how = "reported #1 only (no per-unit data published)"
    else:
        raise ValueError(f"unknown method {method}")

    ranked = sorted(means.items(), key=lambda kv: -kv[1] if higher else kv[1])
    board = ", ".join(f"{v} {_fmt(m)}" for v, m in ranked)
    measured = (data.get("last_updated") or "")[:10]
    evidence = (f"Openbenchmarks {data.get('name', gt['slug'])} ({data.get('page_url', '')}), "
                f"updated {measured}. {gt.get('metric_label', metric)} by provider: {board}. "
                f"Statistically tied for best: {', '.join(tier)} ({how}).")
    return {"tier": tier, "evidence": evidence, "source": data.get("page_url"), "measured": measured,
            "method": how, "board": ranked}


def resolve_all(categories: list[Category], refresh: bool = False, snap_dir: Path = SNAP_DIR) -> dict:
    return {f"{c.id}/{t.id}": resolve_task(t, refresh, snap_dir) for c in categories for t in c.tasks}
