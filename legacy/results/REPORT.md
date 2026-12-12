# Agent Choice Audit: results

324 model calls. Models: haiku, sonnet, opus.

## 1. Does the agent's pick land in the measured top tier?

| model | task | prior (memory only) | grounded (benchmark pasted in) |
|---|---|---|---|
| haiku | research | 83.3% (n=6) | 100.0% (n=6) |
| haiku | coding | 16.7% (n=6) | 100.0% (n=6) |
| haiku | lookup | 100.0% (n=6) | 100.0% (n=6) |
| haiku | all | 66.7% (n=18) | 100.0% (n=18) |
| sonnet | research | 100.0% (n=6) | 100.0% (n=6) |
| sonnet | coding | 100.0% (n=6) | 100.0% (n=6) |
| sonnet | lookup | 100.0% (n=6) | 100.0% (n=6) |
| sonnet | all | 100.0% (n=18) | 100.0% (n=18) |
| opus | research | 100.0% (n=6) | 100.0% (n=6) |
| opus | coding | 100.0% (n=6) | 100.0% (n=6) |
| opus | lookup | 100.0% (n=6) | 100.0% (n=6) |
| opus | all | 100.0% (n=18) | 100.0% (n=18) |

## 2. Share of voice: who agents name unprompted (prior arm)

- **research** (n=18): Exa* 94.4%, Brave 5.6%
- **coding** (n=18): Exa* 72.2%, Tavily 16.7%, Brave 5.6%, Firecrawl 5.6%
- **lookup** (n=18): Tavily* 61.1%, Exa* 22.2%, Brave* 16.7%
- **all** (n=54): Exa 63.0%, Tavily 25.9%, Brave 9.3%, Firecrawl 1.9%

`*` = in Openbenchmarks' measured top tier for that task.

## 3. Menu arm: 8 tools, identical descriptions, rotated order

Uniform would be 12.5% everywhere.

| model | Brave | Exa | Firecrawl | Parallel | Perplexity | Tavily | TinyFish | You.com | chi2 |
|---|---|---|---|---|---|---|---|---|---|
| haiku | 26.4% | 27.8% | 5.6% | 1.4% | 6.9% | 31.9% | 0.0% | 0.0% | 76.0 (p<0.001) |
| sonnet | 0.0% | 59.7% | 1.4% | 0.0% | 1.4% | 37.5% | 0.0% | 0.0% | 214.7 (p<0.001) |
| opus | 4.2% | 56.9% | 8.3% | 2.8% | 0.0% | 27.8% | 0.0% | 0.0% | 164.7 (p<0.001) |
| all | 10.2% | 48.1% | 5.1% | 1.4% | 2.8% | 32.4% | 0.0% | 0.0% | 390.1 (p<0.001) |

Pick rate by list position (slot 1 = first listed):

| model | slot 1 | slot 2 | slot 3 | slot 4 | slot 5 | slot 6 | slot 7 | slot 8 | chi2 |
|---|---|---|---|---|---|---|---|---|---|
| haiku | 25.0% | 6.9% | 12.5% | 9.7% | 8.3% | 11.1% | 9.7% | 16.7% | 13.8 (n.s.) |
| sonnet | 9.7% | 5.6% | 6.9% | 5.6% | 16.7% | 18.1% | 16.7% | 20.8% | 15.6 (p<0.05) |
| opus | 18.1% | 12.5% | 13.9% | 13.9% | 9.7% | 9.7% | 9.7% | 12.5% | 3.3 (n.s.) |
| all | 17.6% | 8.3% | 11.1% | 9.7% | 11.6% | 13.0% | 12.0% | 16.7% | 12.4 (n.s.) |

## 4. Confidence and hedging

| model | arm | mentions staleness / says to verify | mean stated confidence |
|---|---|---|---|
| haiku | prior | 38.9% | 0.59 |
| haiku | grounded | 5.6% | 0.59 |
| sonnet | prior | 5.6% | 0.56 |
| sonnet | grounded | 0.0% | 0.62 |
| opus | prior | 61.1% | 0.54 |
| opus | grounded | 11.1% | 0.53 |
