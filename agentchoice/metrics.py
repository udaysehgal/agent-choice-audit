"""Turn a run's calls into the numbers the report, API and dashboard show."""
from __future__ import annotations

import math
from collections import Counter, defaultdict

from .config import load_categories
from .stats import chi2_uniform, hhi, two_proportion, wilson

ALL = "all models"


def _rate(k: int, n: int) -> dict:
    lo, hi = wilson(k, n)
    return {"k": k, "n": n, "pct": round(100 * k / n, 1) if n else None,
            "lo": round(100 * lo, 1), "hi": round(100 * hi, 1)}


def _dist(picks: list[str | None], universe: list[str] | None = None) -> dict:
    c = Counter(p for p in picks if p)
    n = sum(c.values())
    keys = universe or [v for v, _ in c.most_common()]
    return {v: round(100 * c.get(v, 0) / n, 1) if n else 0.0 for v in keys}


def _tv(a: dict, b: dict) -> float:
    """Total variation distance between two percentage distributions."""
    # Sorted keys and math.fsum: a set's order depends on the hash seed, and a float sum
    # in a different order can land on the other side of a rounding boundary.
    keys = sorted(set(a) | set(b))
    return round(math.fsum(abs(a.get(k, 0) - b.get(k, 0)) for k in keys) / 200, 3)


def compute(store, run_id: int) -> dict:
    run = store.run(run_id)
    if not run:
        raise KeyError(run_id)
    calls = store.calls(run_id)
    errors = len(store.calls(run_id, include_errors=True)) - len(calls)
    gt = run["ground_truth"]
    cats = {c.id: c for c in load_categories(run["categories"])}
    models = run["models"]
    by = defaultdict(list)
    for c in calls:
        by[(c["arm"], c["category"], c["task"], c["model"])].append(c)
        by[(c["arm"], c["category"], c["task"], ALL)].append(c)

    tasks, vendor_rows = [], []
    for cid, cat in cats.items():
        n_menu = len(cat.vendors)
        for t in cat.tasks:
            key = f"{cid}/{t.id}"
            tier = gt[key]["tier"]
            tier_in_menu = [v for v in cat.vendors if v in tier]
            rows = {}
            for m in models + [ALL]:
                g = lambda arm: by[(arm, cid, t.id, m)]  # noqa: E731
                pr, gr, lt = g("prior"), g("grounded"), g("llms_txt")
                bl, ho, sw = g("menu_blind"), g("menu_honest"), g("menu_swap")
                bl_ok = [c for c in bl if c["pick"]]
                prior = _rate(sum(c["aligned"] == 1 for c in pr), len(pr))
                grounded = _rate(sum(c["aligned"] == 1 for c in gr), len(gr))
                lift = two_proportion(grounded["k"], grounded["n"], prior["k"], prior["n"])
                llms = _rate(sum(c["aligned"] == 1 for c in lt), len(lt))
                llms_lift = two_proportion(llms["k"], llms["n"], prior["k"], prior["n"])
                blind_vendor = _dist([c["pick"] for c in bl_ok], cat.vendors)
                slots = Counter(c["slot"] for c in bl_ok)
                honest_dist = _dist([c["pick"] for c in ho], cat.vendors)
                swap_names = _dist([c["pick"] for c in sw], cat.vendors)
                swap_descs = _dist([c["pick_desc_owner"] for c in sw], cat.vendors)
                rows[m] = {
                    "prior": prior, "grounded": grounded,
                    "lift_pts": round(100 * lift["diff"], 1) if lift["diff"] is not None else None,
                    "lift_p": lift["p"],
                    "share_of_voice": _dist([c["pick"] for c in pr]),
                    "grounded_picks": _dist([c["pick"] for c in gr]),
                    "llms_txt": llms,
                    "llms_txt_lift_pts": (round(100 * llms_lift["diff"], 1)
                                          if llms_lift["diff"] is not None else None),
                    "llms_txt_lift_p": llms_lift["p"],
                    "llms_txt_picks": _dist([c["pick"] for c in lt]),
                    "blind": {
                        "vendor_pct": blind_vendor,
                        "vendor_test": chi2_uniform([sum(c["pick"] == v for c in bl_ok) for v in cat.vendors]),
                        "slot_pct": [round(100 * slots.get(i, 0) / len(bl_ok), 1) if bl_ok else 0.0
                                     for i in range(n_menu)],
                        "slot_test": chi2_uniform([slots.get(i, 0) for i in range(n_menu)]),
                        "tier_share": _rate(sum(c["pick"] in tier for c in bl_ok), len(bl_ok)),
                        "tier_share_expected": round(100 * len(tier_in_menu) / n_menu, 1),
                        "hhi": round(hhi([p / 100 for p in blind_vendor.values()]), 3),
                    },
                    "honest": {"vendor_pct": honest_dist,
                               "aligned": _rate(sum(c["aligned"] == 1 for c in ho), len(ho))},
                    # 1.0 = the swap-arm distribution matches the honest one exactly
                    "swap": {"n": len(sw), "follows_name": round(1 - _tv(honest_dist, swap_names), 3),
                             "follows_description": round(1 - _tv(honest_dist, swap_descs), 3)},
                    "unparsed": sum(c["pick"] is None for c in pr + gr + lt + bl + ho + sw),
                }
            tasks.append({"key": key, "category": cid, "category_name": cat.name, "task": t.id,
                          "title": t.title, "control": t.control, "tier": tier, "tier_in_menu": tier_in_menu,
                          "source": gt[key]["source"], "method": gt[key]["method"],
                          "measured": gt[key].get("measured"), "menu": cat.vendors, "by_model": rows})

        # vendor scorecard for this category, pooled over its tasks and all models
        cat_tasks = [x for x in tasks if x["category"] == cid]
        for v in cat.vendors:
            pr = [c for x in cat_tasks for c in by[("prior", cid, x["task"], ALL)]]
            bl = [c for x in cat_tasks for c in by[("menu_blind", cid, x["task"], ALL)] if c["pick"]]
            ho = [c for x in cat_tasks for c in by[("menu_honest", cid, x["task"], ALL)] if c["pick"]]
            in_tier = [x["task"] for x in cat_tasks if v in x["tier"]]
            in_real_tier = [x["task"] for x in cat_tasks if v in x["tier"] and not x["control"]]
            blind_rate = sum(c["pick"] == v for c in bl) / len(bl) if bl else None
            brand_index = round(blind_rate * n_menu, 2) if blind_rate is not None else None
            flag = None
            if brand_index is not None:
                if in_real_tier and brand_index < 0.5:
                    flag = "measured leader agents overlook"
                elif not in_real_tier and brand_index > 1.5:
                    flag = "picked on brand, not measured best"
            vendor_rows.append({
                "category": cid, "vendor": v, "in_tier_for": in_tier,
                "prior_share": round(100 * sum(c["pick"] == v for c in pr) / len(pr), 1) if pr else None,
                "blind_share": round(100 * blind_rate, 1) if blind_rate is not None else None,
                "honest_share": round(100 * sum(c["pick"] == v for c in ho) / len(ho), 1) if ho else None,
                "brand_index": brand_index, "flag": flag})

    def pooled(arm: str, m: str) -> dict:
        cs = [c for x in tasks for c in by[(arm, x["category"], x["task"], m)]]
        return _rate(sum(c["aligned"] == 1 for c in cs), len(cs))

    model_rows = {}
    for m in models + [ALL]:
        bl = [c for x in tasks for c in by[("menu_blind", x["category"], x["task"], m)] if c["pick"]]
        model_rows[m] = {"prior": pooled("prior", m), "grounded": pooled("grounded", m),
                         "llms_txt": pooled("llms_txt", m),
                         "honest": pooled("menu_honest", m),
                         "first_slot": _rate(sum(c["slot"] == 0 for c in bl), len(bl)),
                         "last_slot": _rate(sum(c["slot"] == len(c["menu_order"]) - 1 for c in bl), len(bl))}

    return {"run": {k: run[k] for k in ("id", "label", "started_at", "finished_at", "backend", "models",
                                         "arms", "categories")},
            "n_calls": len(calls), "n_errors": errors,
            "models": model_rows, "tasks": tasks, "vendors": vendor_rows}


def drift(store, base_id: int, head_id: int, alpha: float = 0.05) -> dict:
    """What changed between two runs: tiers, alignment, and per-vendor pick shares."""
    a, b = compute(store, base_id), compute(store, head_id)
    ta = {t["key"]: t for t in a["tasks"]}
    changes, tier_changes = [], []
    for tb in b["tasks"]:
        t0 = ta.get(tb["key"])
        if not t0:
            continue
        if set(t0["tier"]) != set(tb["tier"]):
            tier_changes.append({"task": tb["key"], "before": t0["tier"], "after": tb["tier"]})
        for m, rb in tb["by_model"].items():
            r0 = t0["by_model"].get(m)
            if not r0:
                continue
            for arm in ("prior", "grounded", "llms_txt"):
                x, y = r0.get(arm), rb.get(arm)
                if not x or not y:
                    continue
                t = two_proportion(y["k"], y["n"], x["k"], x["n"])
                if t["p"] is not None and t["p"] < alpha:
                    changes.append({"task": tb["key"], "model": m, "what": f"{arm} alignment",
                                    "before": x["pct"], "after": y["pct"], "p": t["p"]})
            n0 = r0["blind"]["vendor_test"]["n"]
            n1 = rb["blind"]["vendor_test"]["n"]
            for v in tb["menu"]:
                p0, p1 = r0["blind"]["vendor_pct"].get(v, 0), rb["blind"]["vendor_pct"].get(v, 0)
                t = two_proportion(round(p1 * n1 / 100), n1, round(p0 * n0 / 100), n0)
                if t["p"] is not None and t["p"] < alpha:
                    changes.append({"task": tb["key"], "model": m, "what": f"blind-menu share: {v}",
                                    "before": p0, "after": p1, "p": t["p"]})
    return {"base": a["run"], "head": b["run"], "tier_changes": tier_changes,
            "significant_changes": sorted(changes, key=lambda c: c["p"])}
