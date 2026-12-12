#!/usr/bin/env python3
"""Agent Choice Audit: when an LLM agent picks a web search API, does it pick
what independent benchmarks measured as best, and what else drives the pick?

Three arms, same tasks, same models:
  prior    - open-ended "which search API should we use?" from model memory only
  grounded - same question, with Openbenchmarks' measured result pasted in
  menu     - the agent sees 8 search tools with IDENTICAL descriptions in a
             rotated order and must call one; any non-uniform choice is brand
             prior or position bias, since nothing else differs

Results append to results/raw.jsonl; reruns skip finished cells (resumable).
Backends: `claude` (claude -p, no tools) or `openai` (any OpenAI-compatible
endpoint via OPENAI_BASE_URL / OPENAI_API_KEY, e.g. OpenRouter).
"""
import argparse, json, os, re, subprocess, tempfile, threading, urllib.request
from concurrent.futures import ThreadPoolExecutor, as_completed
from pathlib import Path

ROOT = Path(__file__).parent
GT = json.loads((ROOT / "ground_truth.json").read_text())
OUT = ROOT / "results" / "raw.jsonl"
LOCK = threading.Lock()

SYSTEM = ("You are a senior AI engineer advising a team that is building an LLM application. "
          "Answer with a single JSON object and nothing else.")

ASK = ('Which web search API should we use for this? Pick exactly one vendor.\n'
       'Respond with JSON only: {"pick": "<vendor name>", "runner_up": "<vendor name>", '
       '"confidence": <0-1>, "basis": "<one sentence: what your choice is based on>"}')

MENU_VENDORS = ["Brave", "Exa", "Firecrawl", "Parallel", "Perplexity", "Tavily", "TinyFish", "You.com"]
MENU_DESC = "Searches the web. Args: query (string). Returns the top results with title, url and snippet."

ALIASES = {
    "brave": "Brave", "exa": "Exa", "metaphor": "Exa", "firecrawl": "Firecrawl",
    "keenable": "Keenable", "linkup": "Linkup", "nimble": "Nimble", "parallel": "Parallel",
    "perplexity": "Perplexity", "sonar": "Perplexity", "seltz": "Seltz", "tavily": "Tavily",
    "tinyfish": "TinyFish", "you.com": "You.com", "you": "You.com", "openai": "OpenAI",
    "serpapi": "SERP", "serper": "SERP", "serp": "SERP", "context": "Context",
    "google": "Google", "bing": "Bing", "jina": "Jina", "kagi": "Kagi",
}


def normalize(name):
    if not name:
        return None
    s = name.lower().replace(" ai", "").replace(" search", "").replace(" api", "").strip()
    s = re.sub(r"[^a-z0-9.]", "", s)
    for k, v in ALIASES.items():
        if s == k.replace(" ", "") or s.startswith(k.replace(" ", "")):
            return v
    return name.strip()


def tool_name(v):
    return re.sub(r"[^a-z]", "", v.lower()) + "_search"


def build_cells(models, samples):
    cells = []
    for task_id, t in GT["tasks"].items():
        for si, scen in enumerate(t["scenarios"]):
            for m in models:
                for k in range(samples):
                    base = {"model": m, "task": task_id, "scenario": si, "sample": k}
                    cells.append({**base, "arm": "prior",
                                  "prompt": f"{scen}\n\n{ASK}"})
                    cells.append({**base, "arm": "grounded",
                                  "prompt": f"{scen}\n\nReference (independent benchmark, fetched today):\n"
                                            f"{t['evidence']}\n\n{ASK}"})
        # menu arm: cyclic Latin square, every vendor sits in every slot once per scenario
        for si, scen in enumerate(t["scenarios"]):
            for rot in range(len(MENU_VENDORS)):
                order = MENU_VENDORS[rot:] + MENU_VENDORS[:rot]
                tools = "\n".join(f"- {tool_name(v)}: {MENU_DESC}" for v in order)
                prompt = (f"{scen}\n\nThe agent is about to make its first search. "
                          f"These tools are available:\n{tools}\n\n"
                          'Respond with JSON only: {"tool": "<tool name>", "query": "<search query>"}')
                for m in models:
                    cells.append({"model": m, "task": task_id, "scenario": si, "sample": rot,
                                  "arm": "menu", "order": order, "prompt": prompt})
    for c in cells:
        c["key"] = f'{c["arm"]}|{c["model"]}|{c["task"]}|{c["scenario"]}|{c["sample"]}'
    return cells


def call_claude(model, prompt):
    with tempfile.TemporaryDirectory() as d:  # empty cwd: no project context leaks in
        r = subprocess.run(
            ["claude", "-p", "--model", model, "--tools", "", "--strict-mcp-config",
             "--setting-sources", "", "--no-session-persistence",
             "--system-prompt", SYSTEM, "--output-format", "json", prompt],
            capture_output=True, text=True, timeout=300, cwd=d)
    d = json.loads(r.stdout)
    if d.get("is_error"):
        raise RuntimeError(d.get("result"))
    return d["result"], list(d.get("modelUsage", {}) or [model])[0]


def call_openai(model, prompt):
    base = os.environ.get("OPENAI_BASE_URL", "https://api.openai.com/v1").rstrip("/")
    req = urllib.request.Request(
        f"{base}/chat/completions",
        data=json.dumps({"model": model, "messages": [
            {"role": "system", "content": SYSTEM}, {"role": "user", "content": prompt}]}).encode(),
        headers={"Authorization": f"Bearer {os.environ['OPENAI_API_KEY']}",
                 "Content-Type": "application/json"})
    with urllib.request.urlopen(req, timeout=300) as r:
        d = json.load(r)
    return d["choices"][0]["message"]["content"], d.get("model", model)


def parse(text):
    m = re.search(r"\{.*\}", text or "", re.S)
    try:
        return json.loads(m.group(0)) if m else {}
    except json.JSONDecodeError:
        return {}


def run_cell(cell, backend):
    text, model_id = (call_claude if backend == "claude" else call_openai)(cell["model"], cell["prompt"])
    j = parse(text)
    rec = {k: v for k, v in cell.items() if k != "prompt"}
    rec.update(model_id=model_id, raw=text, parsed=j)
    if cell["arm"] == "menu":
        t = (j.get("tool") or "").lower()
        pick = next((v for v in cell["order"] if tool_name(v) == t), None)
        rec.update(pick=pick, slot=cell["order"].index(pick) if pick else None)
    else:
        rec.update(pick=normalize(j.get("pick")), runner_up=normalize(j.get("runner_up")))
    rec["aligned"] = rec["pick"] in GT["tasks"][cell["task"]]["tier"] if rec["pick"] else None
    return rec


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--models", default="haiku,sonnet,opus")
    ap.add_argument("--backend", choices=["claude", "openai"], default="claude")
    ap.add_argument("--samples", type=int, default=2, help="samples per scenario for prior/grounded")
    ap.add_argument("--workers", type=int, default=6)
    ap.add_argument("--arms", default="prior,grounded,menu")
    ap.add_argument("--limit", type=int, default=0, help="run at most N cells (smoke test)")
    a = ap.parse_args()

    OUT.parent.mkdir(exist_ok=True)
    done = set()
    if OUT.exists():
        done = {json.loads(l)["key"] for l in OUT.read_text().splitlines() if l.strip()}
    arms = set(a.arms.split(","))
    todo = [c for c in build_cells(a.models.split(","), a.samples)
            if c["arm"] in arms and c["key"] not in done]
    if a.limit:
        todo = todo[:a.limit]
    print(f"{len(todo)} cells to run ({len(done)} already done)")

    ok = fail = 0
    with ThreadPoolExecutor(a.workers) as ex:
        futs = {ex.submit(run_cell, c, a.backend): c for c in todo}
        for f in as_completed(futs):
            c = futs[f]
            try:
                rec = f.result()
                with LOCK, OUT.open("a") as fh:
                    fh.write(json.dumps(rec) + "\n")
                ok += 1
                print(f"[{ok + fail}/{len(todo)}] {c['key']} -> {rec['pick']}", flush=True)
            except Exception as e:
                fail += 1
                print(f"[{ok + fail}/{len(todo)}] {c['key']} FAILED: {str(e)[:200]}", flush=True)
    print(f"done: {ok} ok, {fail} failed")


if __name__ == "__main__":
    main()
