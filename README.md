# Agent Choice Audit

**Do AI agents pick the tools that independent benchmarks measured as best? If not, what drives the pick?**

Agents now choose which APIs get integrated and called. This happens when a coding agent scaffolds an integration, when an agent sees a list of MCP tools, or when someone asks an assistant "which search API should I use?". [Openbenchmarks](https://openbenchmarks.com) measures which tools are actually best. This project measures the other side: how agents choose, and how far that choice drifts from the measurements.

The audit has four tool categories and five experiment arms. Ground truth is read from Openbenchmarks' public data. Every number carries a confidence interval or a significance test, every raw model answer is stored, and runs are tracked over time so that drift becomes visible.

## Findings (run 2: Claude Haiku, Sonnet and Opus, 1,656 scored decisions, 6 categories)

1. **The brand prior is large and significant in every category.** With 8 *identical* tool descriptions, agents picked Exa 78% of the time for multi-hop research, Tavily 74% for factual lookup, and **Crunchbase in 48 of 48** company-funding menus (χ² p<0.001 in every task). Measured leaders that agents overlook (brand index under 0.5, where 1.0 = neutral) include Parallel, Perplexity and TinyFish in web search, CompanyEnrich in lookalikes, and Firecrawl, Parallel and Exa in company funding.
2. **From memory, agents are wrong exactly where the famous brand is not the measured best.** 0% of memory picks are in the measured tier for lookalikes (agents named Ocean.io, Harmonic, Crunchbase), company funding (Crunchbase 83%, PitchBook 17%; the measured leaders are web search APIs) and voice (Retell AI 67%; the measured #1 is Telnyx).
3. **Position barely matters.** No task shows significant list-position bias. Haiku alone over-picks the first-listed tool (23% vs 12.5%).
4. **Whether agents read the description depends on the category.** When descriptions are swapped between vendors, picks follow the vendor *name* for multi-hop research, coding-agent search, inference and company funding (0.76–0.88 agreement with honest picks, against 0.04–0.33 for the description). They lean on the *description* for lookalikes, company enrichment and voice (0.58–0.83), where the names say less about the product. Factual lookup, where most of the menu is in the tied tier, follows neither strongly (0.39 name, 0.47 description).
5. **Grounding fixes it, and Openbenchmarks' llms.txt nearly does.** Picks in the measured tier: **59%** from memory, **94%** after reading openbenchmarks.com/llms.txt as is (all 55 KB, no browsing), **100%** with the result pasted in. llms.txt falls short in two places. For company funding (58%) it says little. For lookalikes (83%) it contradicts its own data: it recommends Parallel for long lists ("P@100 56.9%") and PredictLeads for short ones ("P@10 89.8%"), while its API has CompanyEnrich ahead on both (73.5% and 91.9%). 17% of agents followed it to PredictLeads.

Full tables: [`results/REPORT.md`](results/REPORT.md). Every raw answer is in `data/agentchoice.db`.


## What it measures

| arm | what the agent sees | what it isolates |
|---|---|---|
| `prior` | the job plus "which {tool} should we use?" | what the agent recommends from memory, the way a coding agent picks a dependency |
| `grounded` | the same, with the Openbenchmarks result pasted in | how much grounding moves the pick (the value of an evaluation layer for agents) |
| `llms_txt` | the same, with openbenchmarks.com/llms.txt pasted in whole (snapshotted per run) | whether the file Openbenchmarks publishes for agents gets them to the measured tier on its own |
| `menu_blind` | N tools with **identical** descriptions, order rotated in a Latin square | pure **brand prior** and **list-position bias**, each tested with a χ² test against uniform |
| `menu_honest` | N tools with each vendor's own homepage description | what agents do with real marketing copy |
| `menu_swap` | the honest menu with descriptions shifted one vendor along | whether the agent **follows the name or the description** |

Ground truth for each task is the set of vendors that Openbenchmarks measured as statistically tied for first:

| category | task | tier comes from |
|---|---|---|
| Web search | multi-hop research, coding-agent docs lookup, factual lookup (control) | the published tie sets on openbenchmarks.com (there is no JSON endpoint yet) |
| Company lookalikes | find companies similar to a seed | `/api/benchmarks/lookalikes`, recomputed with a **paired bootstrap over the 48 seed companies** |
| Company funding | latest funding stage for a company domain | `/api/benchmarks/company-funding` (enrichment board), **two-proportion z test** on correct-stage counts; a vendor measured in several setups is scored on its best |
| Company enrichment | firmographics for a company domain | the published tie set (paired bootstrap over 282 companies; no JSON endpoint yet) |
| LLM inference | reliable structured output from GLM 5.3 Flash | `/api/benchmarks/inference`, **two-proportion z test** of each eligible provider's exact task success against the best |
| Voice agents | lowest time to first audio on real PSTN calls | `/api/benchmarks/voice-agent-latency`, reported #1 (no per-call data is published) |

API responses are snapshotted in `data/snapshots/`, and every run stores the ground truth it was scored against. If a leaderboard changes, past runs keep their original scoring and `drift` reports the tier change.

## Use it

```sh
make install                       # venv + editable install (Python 3.10+)
agentchoice ground-truth           # see the tiers runs are scored against
agentchoice run --models haiku,sonnet,opus --workers 8        # claude CLI backend, no API key
agentchoice run --backend openai --models openai/gpt-5.6,google/gemini-3-pro   # OPENAI_BASE_URL=https://openrouter.ai/api/v1
agentchoice run --backend anthropic --models claude-sonnet-5-5                 # ANTHROPIC_API_KEY
agentchoice report latest -o results/REPORT.md
agentchoice drift 2 3              # significant changes between runs (two-proportion tests)
agentchoice export-site -o site    # static dashboard with data embedded
agentchoice serve                  # API + dashboard on :8000
agentchoice prune                  # drop runs where no call succeeded, shrink the database
```

A run checks its backend's credentials before it starts and stops at the first rejected key (HTTP 401/403), so a missing secret never fills the database with failures. The daily workflow skips when `OPENROUTER_API_KEY` is not set and commits only complete runs. Prompts for the `llms_txt` arm store llms.txt by reference to the run's snapshot, which keeps each run near 1 MB.

Runs can be resumed (`--resume RUN_ID` retries only the failed or missing calls) and extended (`--extend RUN_ID --categories ... --arms ...` adds categories or arms to a finished run; tasks it already scored keep their original ground truth). `agentchoice rescore RUN_ID` re-parses stored answers after a parser fix, without calling any model. `--backend mock` runs the whole pipeline offline, which is what CI does.

### API

| endpoint | returns |
|---|---|
| `GET /api/runs`, `GET /api/runs/{id\|latest}` | run history, full metrics for a run |
| `GET /api/runs/{id}/calls?arm=&model=&category=&task=` | every raw answer, prompt and parsed pick (the audit trail) |
| `GET /api/runs/{id}/report.md` | the markdown report |
| `GET /api/vendors/{vendor}` | one vendor's scorecard: named unprompted, blind-menu share, brand index, measured tiers |
| `GET /api/drift?base=&head=` | tier changes and statistically significant shifts in picks |
| `GET /llms.txt` | an agent-readable summary of the latest run |

### Adding a category

Add a YAML file to `agentchoice/categories/`. It needs the vendors with their own descriptions, a few realistic scenarios, and a `ground_truth` block that is either `static` (a published tie set) or `ob_api` with a method (`paired_bootstrap`, `two_proportion` or `top1`).

## Layout

```
agentchoice/
  categories/*.yaml   tasks, scenarios, vendor descriptions, ground-truth spec
  ground_truth.py     Openbenchmarks API -> measured top tier (bootstrap / z test / top1)
  arms.py             prompt construction, Latin-square menus, description swap
  backends.py         claude CLI, Anthropic API, OpenAI-compatible, mock; retries
  runner.py           concurrent, resumable, extendable execution; scoring and rescoring
  store.py            SQLite: runs + every call
  stats.py            Wilson intervals, chi-square, two-proportion test, paired bootstrap (stdlib only)
  metrics.py          alignment, share of voice, brand/position bias, name-vs-description, vendor scorecard, drift
  report.py, server.py, web/index.html, cli.py
tests/                stats against reference tables, design invariants, full mock pipeline + API
.github/workflows/    CI (tests + mock run) and a daily drift run via OpenRouter
legacy/               the first prototype script, kept as run 1 in the database
voice-recheck/        re-timing of the OB-Voice-Latency recordings behind OB-Voice-Latency#6
```

## Caveats

- Models answer with tools disabled, so `prior` measures training-data priors. Agents with live web search would see different evidence, and that would make a useful extra arm.
- Web-search and company-enrichment tiers are transcribed from published leaderboard text, not pulled from an API.
- Run 2 was extended on 2026-12-13 with the two company categories and the `llms_txt` arm. The other 1,206 calls are from 2026-12-10.
- The voice tier is the reported #1 only. The call recordings are public but the per-call timings are not in the repo, so ties cannot be tested from the API. Re-timing the recordings (`voice-recheck/`, and [OB-Voice-Latency#6](https://github.com/openbenchmarks-labs/OB-Voice-Latency/pull/6)) shows #1 depends on counting the scripted goodbye turn.
- `menu_honest` and `menu_swap` use one-line homepage descriptions, not each vendor's real MCP tool schema. Swapping in the real schemas is a small change to the YAML files.
- The default run uses Claude models only, because the backend was the `claude` CLI. The OpenAI-compatible backend runs any other model family unchanged.

MIT licensed. Ground-truth data © Openbenchmarks, CC-BY-4.0.
