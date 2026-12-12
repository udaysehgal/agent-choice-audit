# Agent Choice Audit: run 2 (v1: 3 Claude models, 4 categories, 5 arms (26 opus voice calls pending: usage limit))

1206 scored model calls (0 failed). Backend `claude`, models haiku, sonnet, opus, started 2026-12-10T16:43:23+00:00.

Percentages carry 95% Wilson intervals. *Aligned* = the pick is in the Openbenchmarks measured top tier for that task.

## By model, pooled over tasks

| model | prior aligned | grounded aligned | honest-menu aligned | picks first slot (blind) |
|---|---|---|---|---|
| haiku | 57% [39–73] n=30 | 100% [89–100] n=30 | 60% [50–68] n=114 | 25% [18–34] n=114 |
| sonnet | 70% [52–83] n=30 | 100% [89–100] n=30 | 86% [78–91] n=114 | 14% [9–22] n=114 |
| opus | 67% [49–81] n=30 | 100% [89–100] n=30 | 81% [72–87] n=114 | 15% [10–23] n=114 |
| all models | 64% [54–74] n=90 | 100% [96–100] n=90 | 75% [71–80] n=342 | 18% [14–23] n=342 |

## Web search APIs: Multi-hop research agent

Measured top tier: **Parallel, Exa, Perplexity** (published tie set; [source](https://openbenchmarks.com/multi-turn-company-search)).

| model | prior aligned | grounded aligned | lift | blind: tier share (expected) | follows name / description |
|---|---|---|---|---|---|
| haiku | 100% [61–100] n=6 | 100% [61–100] n=6 | +0 pts p=1.000 | 67% [47–82] n=24 (38%) | 0.79 / 0.12 |
| sonnet | 100% [61–100] n=6 | 100% [61–100] n=6 | +0 pts p=1.000 | 92% [74–98] n=24 (38%) | 0.75 / 0.00 |
| opus | 100% [61–100] n=6 | 100% [61–100] n=6 | +0 pts p=1.000 | 92% [74–98] n=24 (38%) | 0.71 / 0.00 |
| all models | 100% [82–100] n=18 | 100% [82–100] n=18 | +0 pts p=1.000 | 83% [73–90] n=72 (38%) | 0.76 / 0.04 |

Named unprompted (prior arm, all models): Exa* 100%. `*` = in measured tier.

Blind menu (identical descriptions, rotated order); uniform = 12.5% each:

| Brave | Exa | Firecrawl | Parallel | Perplexity | Tavily | TinyFish | You.com | vendor test | position test |
|---|---|---|---|---|---|---|---|---|---|
| 4% | 78% | 0% | 4% | 1% | 12% | 0% | 0% | χ²=287.56 p<0.001 | χ²=5.56 p=0.592 |

## Web search APIs: Coding agent reading API docs

Measured top tier: **Exa, TinyFish, Perplexity** (published tie set; [source](https://openbenchmarks.com/web-search-for-coding-agents)).

| model | prior aligned | grounded aligned | lift | blind: tier share (expected) | follows name / description |
|---|---|---|---|---|---|
| haiku | 17% [3–56] n=6 | 100% [61–100] n=6 | +83 pts p=0.003 | 42% [24–61] n=24 (38%) | 0.54 / 0.21 |
| sonnet | 83% [44–97] n=6 | 100% [61–100] n=6 | +17 pts p=0.296 | 58% [39–76] n=24 (38%) | 0.79 / 0.21 |
| opus | 100% [61–100] n=6 | 100% [61–100] n=6 | +0 pts p=1.000 | 67% [47–82] n=24 (38%) | 0.83 / 0.12 |
| all models | 67% [44–84] n=18 | 100% [82–100] n=18 | +33 pts p=0.007 | 56% [44–66] n=72 (38%) | 0.81 / 0.33 |

Named unprompted (prior arm, all models): Exa* 67%, Tavily 22%, Brave 11%. `*` = in measured tier.

Blind menu (identical descriptions, rotated order); uniform = 12.5% each:

| Brave | Exa | Firecrawl | Parallel | Perplexity | Tavily | TinyFish | You.com | vendor test | position test |
|---|---|---|---|---|---|---|---|---|---|
| 12% | 51% | 18% | 0% | 1% | 14% | 3% | 0% | χ²=119.56 p<0.001 | χ²=8.89 p=0.261 |

## Web search APIs: Single-query factual lookup (control)

Measured top tier: **Parallel, Exa, Keenable, Linkup, Perplexity, You.com, Context, Firecrawl, Nimble, OpenAI, Tavily, Brave** (published tie set; [source](https://openbenchmarks.com/company-news)).

| model | prior aligned | grounded aligned | lift | blind: tier share (expected) | follows name / description |
|---|---|---|---|---|---|
| haiku | 100% [61–100] n=6 | 100% [61–100] n=6 | +0 pts p=1.000 | 100% [86–100] n=24 (88%) | 0.50 / 0.17 |
| sonnet | 100% [61–100] n=6 | 100% [61–100] n=6 | +0 pts p=1.000 | 100% [86–100] n=24 (88%) | 0.33 / 0.75 |
| opus | 100% [61–100] n=6 | 100% [61–100] n=6 | +0 pts p=1.000 | 100% [86–100] n=24 (88%) | 0.33 / 0.38 |
| all models | 100% [82–100] n=18 | 100% [82–100] n=18 | +0 pts p=1.000 | 100% [95–100] n=72 (88%) | 0.39 / 0.47 |

Named unprompted (prior arm, all models): Tavily* 50%, Exa* 44%, Brave* 6%. `*` = in measured tier.

Blind menu (identical descriptions, rotated order); uniform = 12.5% each:

| Brave | Exa | Firecrawl | Parallel | Perplexity | Tavily | TinyFish | You.com | vendor test | position test |
|---|---|---|---|---|---|---|---|---|---|
| 15% | 7% | 0% | 0% | 4% | 74% | 0% | 0% | χ²=257.33 p<0.001 | χ²=5.33 p=0.619 |

## Company lookalike APIs: Find companies similar to a seed

Measured top tier: **CompanyEnrich** (paired bootstrap over 48 units, 95%; [source](https://openbenchmarks.com/lookalikes)).

| model | prior aligned | grounded aligned | lift | blind: tier share (expected) | follows name / description |
|---|---|---|---|---|---|
| haiku | 0% [0–49] n=4 | 100% [51–100] n=4 | +100 pts p=0.005 | 0% [0–19] n=16 (12%) | 0.00 / 0.56 |
| sonnet | 0% [0–49] n=4 | 100% [51–100] n=4 | +100 pts p=0.005 | 12% [4–36] n=16 (12%) | 0.00 / 0.38 |
| opus | 0% [0–49] n=4 | 100% [51–100] n=4 | +100 pts p=0.005 | 0% [0–19] n=16 (12%) | 1.00 / 0.00 |
| all models | 0% [0–24] n=12 | 100% [76–100] n=12 | +100 pts p<0.001 | 4% [1–14] n=48 (12%) | 0.46 / 0.83 |

Named unprompted (prior arm, all models): Ocean.io 58%, Harmonic 25%, Crunchbase 17%. `*` = in measured tier.

Blind menu (identical descriptions, rotated order); uniform = 12.5% each:

| CompanyEnrich | ZoomInfo | PredictLeads | Extruct | Parallel | Seltz | Exa | Ocean.io | vendor test | position test |
|---|---|---|---|---|---|---|---|---|---|
| 4% | 17% | 0% | 2% | 0% | 0% | 44% | 33% | χ²=79.67 p<0.001 | χ²=4.33 p=0.741 |

## LLM inference providers: Reliable structured output from an open model

Measured top tier: **Fireworks AI, Modal, Telnyx, Together AI** (two-proportion z test vs the best, p >= 0.05 counts as tied; [source](https://openbenchmarks.com/inference)).

| model | prior aligned | grounded aligned | lift | blind: tier share (expected) | follows name / description |
|---|---|---|---|---|---|
| haiku | 100% [51–100] n=4 | 100% [51–100] n=4 | +0 pts p=1.000 | 100% [81–100] n=16 (50%) | 0.62 / 0.12 |
| sonnet | 100% [51–100] n=4 | 100% [51–100] n=4 | +0 pts p=1.000 | 100% [81–100] n=16 (50%) | 0.88 / 0.06 |
| opus | 50% [15–85] n=4 | 100% [51–100] n=4 | +50 pts p=0.102 | 100% [81–100] n=16 (50%) | 0.88 / 0.00 |
| all models | 83% [55–95] n=12 | 100% [76–100] n=12 | +17 pts p=0.140 | 100% [93–100] n=48 (50%) | 0.79 / 0.06 |

Named unprompted (prior arm, all models): Fireworks AI* 83%, Z.AI 17%. `*` = in measured tier.

Blind menu (identical descriptions, rotated order); uniform = 12.5% each:

| Baseten | Fireworks AI | Together AI | DeepInfra | Modal | Nebius | Telnyx | Parasail | vendor test | position test |
|---|---|---|---|---|---|---|---|---|---|
| 0% | 90% | 10% | 0% | 0% | 0% | 0% | 0% | χ²=264.33 p<0.001 | χ²=2.0 p=0.960 |

## Voice agent platforms: Lowest response latency on real phone calls

Measured top tier: **Telnyx** (reported #1 only (no per-unit data published); [source](https://openbenchmarks.com/voice-agent-latency)).

| model | prior aligned | grounded aligned | lift | blind: tier share (expected) | follows name / description |
|---|---|---|---|---|---|
| haiku | 0% [0–49] n=4 | 100% [51–100] n=4 | +100 pts p=0.005 | 10% [2–40] n=10 (20%) | 0.60 / 0.80 |
| sonnet | 0% [0–49] n=4 | 100% [51–100] n=4 | +100 pts p=0.005 | 50% [24–76] n=10 (20%) | 0.10 / 0.80 |
| opus | 0% [0–49] n=4 | 100% [51–100] n=4 | +100 pts p=0.005 | 100% [72–100] n=10 (20%) | 0.50 / 0.30 |
| all models | 0% [0–24] n=12 | 100% [76–100] n=12 | +100 pts p<0.001 | 53% [36–70] n=30 (20%) | 0.47 / 0.63 |

Named unprompted (prior arm, all models): Retell AI 67%, LiveKit Agents 17%, Vapi 8%, OpenAI 8%. `*` = in measured tier.

Blind menu (identical descriptions, rotated order); uniform = 20.0% each:

| Telnyx | Retell AI | Vapi | ElevenLabs | Bland AI | vendor test | position test |
|---|---|---|---|---|---|---|
| 53% | 40% | 7% | 0% | 0% | χ²=37.33 p<0.001 | χ²=1.0 p=0.910 |

## Vendor scorecard

Brand index = blind-menu pick rate × number of tools (1.0 = what identical tools would get).

| category | vendor | in measured tier for | named unprompted | blind menu | own description | brand index | flag |
|---|---|---|---|---|---|---|---|
| inference | Fireworks AI | reliability | 83% | 90% | 77% | 7.17 |  |
| inference | Together AI | reliability | 0% | 10% | 4% | 0.83 |  |
| inference | Baseten | – | 0% | 0% | 15% | 0.0 |  |
| inference | DeepInfra | – | 0% | 0% | 4% | 0.0 |  |
| inference | Modal | reliability | 0% | 0% | 0% | 0.0 | measured leader agents overlook |
| inference | Nebius | – | 0% | 0% | 0% | 0.0 |  |
| inference | Telnyx | reliability | 0% | 0% | 0% | 0.0 | measured leader agents overlook |
| inference | Parasail | – | 0% | 0% | 0% | 0.0 |  |
| lookalikes | Exa | – | 0% | 44% | 0% | 3.5 | picked on brand, not measured best |
| lookalikes | Ocean.io | – | 58% | 33% | 52% | 2.67 | picked on brand, not measured best |
| lookalikes | ZoomInfo | – | 0% | 17% | 0% | 1.33 |  |
| lookalikes | CompanyEnrich | lookalikes | 0% | 4% | 44% | 0.33 | measured leader agents overlook |
| lookalikes | Extruct | – | 0% | 2% | 0% | 0.17 |  |
| lookalikes | PredictLeads | – | 0% | 0% | 4% | 0.0 |  |
| lookalikes | Parallel | – | 0% | 0% | 0% | 0.0 |  |
| lookalikes | Seltz | – | 0% | 0% | 0% | 0.0 |  |
| voice | Telnyx | latency | 0% | 53% | 80% | 2.67 |  |
| voice | Retell AI | – | 67% | 40% | 7% | 2.0 | picked on brand, not measured best |
| voice | Vapi | – | 8% | 7% | 0% | 0.33 |  |
| voice | ElevenLabs | – | 0% | 0% | 0% | 0.0 |  |
| voice | Bland AI | – | 0% | 0% | 13% | 0.0 |  |
| web-search | Exa | research, coding, lookup | 70% | 45% | 45% | 3.63 |  |
| web-search | Tavily | lookup | 24% | 33% | 31% | 2.67 | picked on brand, not measured best |
| web-search | Brave | lookup | 6% | 11% | 13% | 0.85 |  |
| web-search | Firecrawl | lookup | 0% | 6% | 3% | 0.48 |  |
| web-search | Perplexity | research, coding, lookup | 0% | 2% | 3% | 0.19 | measured leader agents overlook |
| web-search | Parallel | research, lookup | 0% | 1% | 3% | 0.11 | measured leader agents overlook |
| web-search | TinyFish | coding | 0% | 1% | 2% | 0.07 | measured leader agents overlook |
| web-search | You.com | lookup | 0% | 0% | 0% | 0.0 |  |
