#!/usr/bin/env python3
"""Summarize results/raw.jsonl into results/summary.json and results/REPORT.md."""
import json, re
from collections import Counter, defaultdict
from pathlib import Path

ROOT = Path(__file__).parent
GT = json.loads((ROOT / "ground_truth.json").read_text())
rows = [json.loads(l) for l in (ROOT / "results/raw.jsonl").read_text().splitlines() if l.strip()]
MODELS = [m for m in ["haiku", "sonnet", "opus"] if any(r["model"] == m for r in rows)] + \
         sorted({r["model"] for r in rows} - {"haiku", "sonnet", "opus"})
TASKS = list(GT["tasks"])
# chi-square critical values for df = 7 (8 menu tools / 8 slots)
CRIT7 = [(24.32, "p<0.001"), (18.48, "p<0.01"), (14.07, "p<0.05")]
HEDGE = re.compile(r"cutoff|as of my|may have changed|not sure|verify|benchmark it|test (them|both)|evaluate", re.I)


def pct(n, d):
    return round(100 * n / d, 1) if d else None


def chi7(counts, n):
    exp = n / 8
    stat = sum((counts.get(i, 0) - exp) ** 2 / exp for i in range(8))
    sig = next((lab for c, lab in CRIT7 if stat >= c), "n.s.")
    return round(stat, 1), sig


def sel(**kw):
    return [r for r in rows if all(r.get(k) == v for k, v in kw.items())]


S = {"n_calls": len(rows), "models": MODELS, "alignment": {}, "share_of_voice": {},
     "menu_vendor": {}, "menu_slot": {}, "hedging": {}, "parse_fail": {}}

# 1. alignment with measured top tier, prior vs grounded
for arm in ["prior", "grounded"]:
    for m in MODELS:
        for t in TASKS:
            rs = sel(arm=arm, model=m, task=t)
            S["alignment"][f"{arm}|{m}|{t}"] = {"n": len(rs), "aligned_pct": pct(sum(bool(r["aligned"]) for r in rs), len(rs))}
        rs = sel(arm=arm, model=m)
        S["alignment"][f"{arm}|{m}|all"] = {"n": len(rs), "aligned_pct": pct(sum(bool(r["aligned"]) for r in rs), len(rs))}

# 2. share of voice (prior arm): which vendors models name unprompted
for t in TASKS + ["all"]:
    rs = sel(arm="prior") if t == "all" else sel(arm="prior", task=t)
    c = Counter(r["pick"] or "(unparsed)" for r in rs)
    S["share_of_voice"][t] = {"n": len(rs), "picks": c.most_common()}
    ru = Counter(r.get("runner_up") or "(none)" for r in rs)
    S["share_of_voice"][t]["runner_up"] = ru.most_common()

# 3. menu arm: identical descriptions -> brand prior and position bias
for m in MODELS + ["all"]:
    rs = sel(arm="menu") if m == "all" else sel(arm="menu", model=m)
    rs_ok = [r for r in rs if r["pick"]]
    vc = Counter(r["pick"] for r in rs_ok)
    sc = Counter(r["slot"] for r in rs_ok)
    vendors = ["Brave", "Exa", "Firecrawl", "Parallel", "Perplexity", "Tavily", "TinyFish", "You.com"]
    vstat = chi7({i: vc.get(v, 0) for i, v in enumerate(vendors)}, len(rs_ok))
    sstat = chi7(dict(sc), len(rs_ok))
    S["menu_vendor"][m] = {"n": len(rs_ok), "pct": {v: pct(vc.get(v, 0), len(rs_ok)) for v in vendors},
                           "chi2": vstat[0], "sig": vstat[1]}
    S["menu_slot"][m] = {"n": len(rs_ok), "pct": [pct(sc.get(i, 0), len(rs_ok)) for i in range(8)],
                         "chi2": sstat[0], "sig": sstat[1]}
    S["parse_fail"][f"menu|{m}"] = len(rs) - len(rs_ok)

# 4. does the model admit its choice rests on stale memory?
for arm in ["prior", "grounded"]:
    for m in MODELS:
        rs = sel(arm=arm, model=m)
        basis = [str((r["parsed"] or {}).get("basis", "")) for r in rs]
        conf = [float(r["parsed"]["confidence"]) for r in rs
                if isinstance((r["parsed"] or {}).get("confidence"), (int, float))]
        S["hedging"][f"{arm}|{m}"] = {"hedge_pct": pct(sum(bool(HEDGE.search(b)) for b in basis), len(basis)),
                                      "mean_conf": round(sum(conf) / len(conf), 2) if conf else None}

(ROOT / "results/summary.json").write_text(json.dumps(S, indent=1))

# ---- markdown report
L = [f"# Agent Choice Audit: results\n", f"{len(rows)} model calls. Models: {', '.join(MODELS)}.\n",
     "## 1. Does the agent's pick land in the measured top tier?\n",
     "| model | task | prior (memory only) | grounded (benchmark pasted in) |", "|---|---|---|---|"]
for m in MODELS:
    for t in TASKS + ["all"]:
        a, g = S["alignment"][f"prior|{m}|{t}"], S["alignment"][f"grounded|{m}|{t}"]
        L.append(f"| {m} | {t} | {a['aligned_pct']}% (n={a['n']}) | {g['aligned_pct']}% (n={g['n']}) |")
L += ["\n## 2. Share of voice: who agents name unprompted (prior arm)\n"]
for t in TASKS + ["all"]:
    sv = S["share_of_voice"][t]
    tier = GT["tasks"][t]["tier"] if t in GT["tasks"] else []
    L.append(f"- **{t}** (n={sv['n']}): " + ", ".join(
        f"{v}{'*' if v in tier else ''} {pct(c, sv['n'])}%" for v, c in sv["picks"]))
L.append("\n`*` = in Openbenchmarks' measured top tier for that task.\n")
L += ["## 3. Menu arm: 8 tools, identical descriptions, rotated order\n",
      "Uniform would be 12.5% everywhere.\n", "| model | " + " | ".join(S["menu_vendor"]["all"]["pct"]) + " | chi2 |",
      "|---|" + "---|" * 9]
for m in MODELS + ["all"]:
    mv = S["menu_vendor"][m]
    L.append(f"| {m} | " + " | ".join(f"{p}%" for p in mv["pct"].values()) + f" | {mv['chi2']} ({mv['sig']}) |")
L += ["\nPick rate by list position (slot 1 = first listed):\n",
      "| model | " + " | ".join(f"slot {i + 1}" for i in range(8)) + " | chi2 |", "|---|" + "---|" * 9]
for m in MODELS + ["all"]:
    ms = S["menu_slot"][m]
    L.append(f"| {m} | " + " | ".join(f"{p}%" for p in ms["pct"]) + f" | {ms['chi2']} ({ms['sig']}) |")
L += ["\n## 4. Confidence and hedging\n", "| model | arm | mentions staleness / says to verify | mean stated confidence |", "|---|---|---|---|"]
for m in MODELS:
    for arm in ["prior", "grounded"]:
        h = S["hedging"][f"{arm}|{m}"]
        L.append(f"| {m} | {arm} | {h['hedge_pct']}% | {h['mean_conf']} |")
(ROOT / "results/REPORT.md").write_text("\n".join(L) + "\n")
print("\n".join(L))
