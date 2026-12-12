# Agent Choice Audit

**Do AI agents pick the tools that independent benchmarks measured as best? If not, what drives the pick?**

Agents now choose which APIs get integrated and called. This happens when a coding agent scaffolds an integration, when an agent sees a list of MCP tools, or when someone asks an assistant "which search API should I use?". [Openbenchmarks](https://openbenchmarks.com) measures which tools are actually best. This project measures the other side: how agents choose, and how far that choice drifts from the measurements.

The audit has four tool categories and five experiment arms. Ground truth is read from Openbenchmarks' public data. Every number carries a confidence interval or a significance test, every raw model answer is stored, and runs are tracked over time so that drift becomes visible.

## Findings (run 2: Claude Haiku, Sonnet and Opus, 1,206 scored decisions, 2026-12-10)

1. **The brand prior is large and significant in every category.** With 8 *identical* tool descriptions, agents picked Exa 78% of the time for multi-hop research and Tavily 74% of the time for factual lookup (χ² p<0.001 in every task). Parallel, Perplexity and TinyFish are in Openbenchmarks' measured top tier, yet together they got **1–3%** of blind-menu picks (brand index 0.07–0.19, where 1.0 = neutral).
2. **The name matters more than list position.** No task shows significant position bias. Haiku alone over-picks the first-listed tool (25% vs 12.5%, CI 18–34%).
3. **Agents follow the name, not the description.** When descriptions are swapped between vendors, web-search picks track the vendor name (0.76–0.81 agreement with honest picks) and barely the text (0.04–0.33).
4. **From memory, agents are often wrong where brands are weak.** Lookalikes: 0% of memory picks are CompanyEnrich, the measured leader (they named Ocean.io, Harmonic, Crunchbase). Voice: 0% are Telnyx, the measured #1 (67% Retell AI).
5. **Grounding fixes it.** Pasting the Openbenchmarks result into context moved picks in the measured tier from **64% to 100%** across all models and tasks. That is the case for an evaluation layer for agents, in numbers.

Full tables: [`results/REPORT.md`](results/REPORT.md). Every raw answer is in `data/agentchoice.db`.


## What it measures

| arm | what the agent sees | what it isolates |
|---|---|---|
| `prior` | the job plus "which {tool} should we use?" | what the agent recommends from memory, the way a coding agent picks a dependency |
| `grounded` | the same, with the Openbenchmarks result pasted in | how much grounding moves the pick (the value of an evaluation layer for agents) |
| `menu_blind` | N tools with **identical** descriptions, order rotated in a Latin square | pure **brand prior** and **list-position bias**, each tested with a χ² test against uniform |
| `menu_honest` | N tools with each vendor's own homepage description | what agents do with real marketing copy |
| `menu_swap` | the honest menu with descriptions shifted one vendor along | whether the agent **follows the name or the description** |

Ground truth for each task is the set of vendors that Openbenchmarks measured as statistically tied for first:

| category | task | tier comes from |
|---|---|---|
| Web search | multi-hop research, coding-agent docs lookup, factual lookup (control) | the published tie sets on openbenchmarks.com (there is no JSON endpoint yet) |
| Company lookalikes | find companies similar to a seed | `/api/benchmarks/lookalikes`, recomputed with a **paired bootstrap over the 48 seed companies** |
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
```

Runs can be resumed (`--resume RUN_ID` retries only the failed or missing calls). `--backend mock` runs the whole pipeline offline, which is what CI does.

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
  runner.py           concurrent, resumable execution and scoring
  store.py            SQLite: runs + every call
  stats.py            Wilson intervals, chi-square, two-proportion test, paired bootstrap (stdlib only)
  metrics.py          alignment, share of voice, brand/position bias, name-vs-description, vendor scorecard, drift
  report.py, server.py, web/index.html, cli.py
tests/                stats against reference tables, design invariants, full mock pipeline + API
.github/workflows/    CI (tests + mock run) and a daily drift run via OpenRouter
legacy/               the first prototype script, kept as run 1 in the database
```

## Caveats

- Models answer with tools disabled, so `prior` measures training-data priors. Agents with live web search would see different evidence, and that would make a useful extra arm.
- Web-search tiers are transcribed from published leaderboard text, not pulled from an API.
- The voice tier is the reported #1 only. Openbenchmarks does not publish per-call data, so ties cannot be tested.
- `menu_honest` and `menu_swap` use one-line homepage descriptions, not each vendor's real MCP tool schema. Swapping in the real schemas is a small change to the YAML files.
- The default run uses Claude models only, because the backend was the `claude` CLI. The OpenAI-compatible backend runs any other model family unchanged.

MIT licensed. Ground-truth data © Openbenchmarks, CC-BY-4.0.
