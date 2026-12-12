"""Markdown report for one run."""
from __future__ import annotations

ALL = "all models"


def _ci(r: dict) -> str:
    return "–" if not r["n"] else f"{r['pct']:.0f}% [{r['lo']:.0f}–{r['hi']:.0f}] n={r['n']}"


def _p(p) -> str:
    if p is None:
        return "–"
    return "p<0.001" if p < 0.001 else f"p={p:.3f}"


def render(m: dict) -> str:
    run = m["run"]
    L = [f"# Agent Choice Audit: run {run['id']}{' (' + run['label'] + ')' if run['label'] else ''}", "",
         f"{m['n_calls']} scored model calls ({m['n_errors']} failed). Backend `{run['backend']}`, "
         f"models {', '.join(run['models'])}, started {run['started_at']}.", "",
         "Percentages carry 95% Wilson intervals. *Aligned* = the pick is in the Openbenchmarks "
         "measured top tier for that task.", "", "## By model, pooled over tasks", "",
         "| model | prior aligned | grounded aligned | llms.txt aligned | honest-menu aligned | picks first slot (blind) |",
         "|---|---|---|---|---|---|"]
    for name, r in m["models"].items():
        L.append(f"| {name} | {_ci(r['prior'])} | {_ci(r['grounded'])} | {_ci(r['llms_txt'])} | "
                 f"{_ci(r['honest'])} | {_ci(r['first_slot'])} |")

    for t in m["tasks"]:
        a = t["by_model"][ALL]
        L += ["", f"## {t['category_name']}: {t['title']}", "",
              f"Measured top tier: **{', '.join(t['tier'])}** ({t['method']}; [source]({t['source']})).", "",
              "| model | prior aligned | grounded aligned | lift | llms.txt aligned | blind: tier share (expected) | follows name / description |",
              "|---|---|---|---|---|---|---|"]
        for name, r in t["by_model"].items():
            b = r["blind"]
            lift = "–" if r["lift_pts"] is None else f"{r['lift_pts']:+.0f} pts {_p(r['lift_p'])}"
            L.append(f"| {name} | {_ci(r['prior'])} | {_ci(r['grounded'])} | {lift} | {_ci(r['llms_txt'])} | "
                     f"{_ci(b['tier_share'])} ({b['tier_share_expected']:.0f}%) | "
                     f"{r['swap']['follows_name']:.2f} / {r['swap']['follows_description']:.2f} |")
        sov = ", ".join(f"{v}{'*' if v in t['tier'] else ''} {p:.0f}%" for v, p in a["share_of_voice"].items())
        L += ["", f"Named unprompted (prior arm, all models): {sov or '–'}. `*` = in measured tier.", ""]
        lt = ", ".join(f"{v}{'*' if v in t['tier'] else ''} {p:.0f}%" for v, p in a["llms_txt_picks"].items())
        if lt:
            L += [f"Picked after reading llms.txt (all models): {lt}.", ""]
        L += [
              "Blind menu (identical descriptions, rotated order); uniform = "
              f"{100 / len(t['menu']):.1f}% each:", "",
              "| " + " | ".join(t["menu"]) + " | vendor test | position test |",
              "|" + "---|" * (len(t["menu"]) + 2),
              "| " + " | ".join(f"{a['blind']['vendor_pct'][v]:.0f}%" for v in t["menu"]) +
              f" | χ²={a['blind']['vendor_test']['chi2']} {_p(a['blind']['vendor_test']['p'])} | "
              f"χ²={a['blind']['slot_test']['chi2']} {_p(a['blind']['slot_test']['p'])} |"]

    L += ["", "## Vendor scorecard", "",
          "Brand index = blind-menu pick rate × number of tools (1.0 = what identical tools would get).", "",
          "| category | vendor | in measured tier for | named unprompted | blind menu | own description | brand index | flag |",
          "|---|---|---|---|---|---|---|---|"]
    for v in sorted(m["vendors"], key=lambda r: (r["category"], -(r["brand_index"] or 0))):
        f = lambda x: "–" if x is None else f"{x:.0f}%"  # noqa: E731
        L.append(f"| {v['category']} | {v['vendor']} | {', '.join(v['in_tier_for']) or '–'} | {f(v['prior_share'])} | "
                 f"{f(v['blind_share'])} | {f(v['honest_share'])} | {v['brand_index'] if v['brand_index'] is not None else '–'} | "
                 f"{v['flag'] or ''} |")
    return "\n".join(L) + "\n"
