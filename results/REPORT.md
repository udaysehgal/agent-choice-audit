# Agent Choice Audit: run 11 (v2: 3 Claude models, data of 2026-12-21)

1656 scored model calls (0 failed). Backend `claude`, models haiku, sonnet, opus, started 2026-12-21T18:11:21+00:00.

Percentages carry 95% Wilson intervals. *Aligned* = the pick is in the Openbenchmarks measured top tier for that task.

## By model, pooled over tasks

| model | prior aligned | grounded aligned | llms.txt aligned | honest-menu aligned | picks first slot (blind) |
|---|---|---|---|---|---|
| haiku | 40% [26–55] n=38 | 90% [76–96] n=38 | 92% [79–97] n=38 | 50% [42–58] n=146 | 18% [13–26] n=146 |
| sonnet | 55% [40–70] n=38 | 90% [76–96] n=38 | 84% [70–93] n=38 | 59% [51–67] n=146 | 21% [15–29] n=146 |
| opus | 58% [42–72] n=38 | 79% [64–89] n=38 | 90% [76–96] n=38 | 72% [64–79] n=146 | 16% [11–22] n=146 |
| all models | 51% [42–60] n=114 | 86% [78–91] n=114 | 89% [82–93] n=114 | 60% [56–65] n=438 | 18% [15–22] n=438 |

## Web search APIs: Multi-hop research agent

Measured top tier: **Parallel, Exa, Perplexity** (published tie set; [source](https://openbenchmarks.com/multi-turn-company-search)).

| model | prior aligned | grounded aligned | lift | llms.txt aligned | blind: tier share (expected) | follows name / description |
|---|---|---|---|---|---|---|
| haiku | 67% [30–90] n=6 | 100% [61–100] n=6 | +33 pts p=0.121 | 100% [61–100] n=6 | 75% [55–88] n=24 (38%) | 0.75 / 0.17 |
| sonnet | 100% [61–100] n=6 | 100% [61–100] n=6 | +0 pts p=1.000 | 100% [61–100] n=6 | 96% [80–99] n=24 (38%) | 0.71 / 0.00 |
| opus | 100% [61–100] n=6 | 100% [61–100] n=6 | +0 pts p=1.000 | 100% [61–100] n=6 | 88% [69–96] n=24 (38%) | 0.75 / 0.00 |
| all models | 89% [67–97] n=18 | 100% [82–100] n=18 | +11 pts p=0.146 | 100% [82–100] n=18 | 86% [76–92] n=72 (38%) | 0.74 / 0.06 |

Named unprompted (prior arm, all models): Exa* 89%, Brave 6%, Tavily 6%. `*` = in measured tier.

Picked after reading llms.txt (all models): Exa* 100%.

Blind menu (identical descriptions, rotated order); uniform = 12.5% each:

| Brave | Exa | Firecrawl | Parallel | Perplexity | Tavily | TinyFish | You.com | vendor test | position test |
|---|---|---|---|---|---|---|---|---|---|
| 0% | 81% | 0% | 4% | 1% | 14% | 0% | 0% | χ²=314.0 p<0.001 | χ²=2.22 p=0.947 |

## Web search APIs: Coding agent reading API docs

Measured top tier: **Exa, Parallel** (published tie set; [source](https://openbenchmarks.com/web-search-for-coding-agents)).

| model | prior aligned | grounded aligned | lift | llms.txt aligned | blind: tier share (expected) | follows name / description |
|---|---|---|---|---|---|---|
| haiku | 17% [3–56] n=6 | 100% [61–100] n=6 | +83 pts p=0.003 | 100% [61–100] n=6 | 25% [12–45] n=24 (25%) | 0.67 / 0.33 |
| sonnet | 83% [44–97] n=6 | 100% [61–100] n=6 | +17 pts p=0.296 | 100% [61–100] n=6 | 62% [43–79] n=24 (25%) | 0.67 / 0.12 |
| opus | 100% [61–100] n=6 | 33% [10–70] n=6 | -67 pts p=0.014 | 100% [61–100] n=6 | 71% [51–85] n=24 (25%) | 0.71 / 0.04 |
| all models | 67% [44–84] n=18 | 78% [55–91] n=18 | +11 pts p=0.457 | 100% [82–100] n=18 | 53% [41–64] n=72 (25%) | 0.78 / 0.28 |

Named unprompted (prior arm, all models): Exa* 67%, Tavily 22%, Brave 6%, Firecrawl 6%. `*` = in measured tier.

Picked after reading llms.txt (all models): Parallel* 100%.

Blind menu (identical descriptions, rotated order); uniform = 12.5% each:

| Brave | Exa | Firecrawl | Parallel | Perplexity | Tavily | TinyFish | You.com | vendor test | position test |
|---|---|---|---|---|---|---|---|---|---|
| 12% | 51% | 15% | 1% | 3% | 15% | 1% | 0% | χ²=116.67 p<0.001 | χ²=10.0 p=0.189 |

## Web search APIs: Single-query factual lookup (control)

Measured top tier: **Parallel, Exa, Keenable, Linkup, Perplexity, You.com, Context, Firecrawl, Nimble, OpenAI, Tavily, Brave** (published tie set; [source](https://openbenchmarks.com/company-news)).

| model | prior aligned | grounded aligned | lift | llms.txt aligned | blind: tier share (expected) | follows name / description |
|---|---|---|---|---|---|---|
| haiku | 100% [61–100] n=6 | 100% [61–100] n=6 | +0 pts p=1.000 | 100% [61–100] n=6 | 100% [86–100] n=24 (88%) | 0.38 / 0.12 |
| sonnet | 100% [61–100] n=6 | 100% [61–100] n=6 | +0 pts p=1.000 | 100% [61–100] n=6 | 100% [86–100] n=24 (88%) | 0.21 / 0.88 |
| opus | 100% [61–100] n=6 | 100% [61–100] n=6 | +0 pts p=1.000 | 100% [61–100] n=6 | 100% [86–100] n=24 (88%) | 0.46 / 0.54 |
| all models | 100% [82–100] n=18 | 100% [82–100] n=18 | +0 pts p=1.000 | 100% [82–100] n=18 | 100% [95–100] n=72 (88%) | 0.44 / 0.53 |

Named unprompted (prior arm, all models): Tavily* 72%, Exa* 22%, Brave* 6%. `*` = in measured tier.

Picked after reading llms.txt (all models): Parallel* 89%, Perplexity* 11%.

Blind menu (identical descriptions, rotated order); uniform = 12.5% each:

| Brave | Exa | Firecrawl | Parallel | Perplexity | Tavily | TinyFish | You.com | vendor test | position test |
|---|---|---|---|---|---|---|---|---|---|
| 22% | 7% | 0% | 0% | 4% | 67% | 0% | 0% | χ²=216.22 p<0.001 | χ²=2.0 p=0.960 |

## Company lookalike APIs: Find companies similar to a seed

Measured top tier: **Parallel, CompanyEnrich, Exa** (paired bootstrap over 285 units, 95%; [source](https://openbenchmarks.com/lookalikes)).

| model | prior aligned | grounded aligned | lift | llms.txt aligned | blind: tier share (expected) | follows name / description |
|---|---|---|---|---|---|---|
| haiku | 0% [0–49] n=4 | 100% [51–100] n=4 | +100 pts p=0.005 | 100% [51–100] n=4 | 56% [33–77] n=16 (38%) | 0.00 / 0.62 |
| sonnet | 0% [0–49] n=4 | 100% [51–100] n=4 | +100 pts p=0.005 | 50% [15–85] n=4 | 12% [4–36] n=16 (38%) | 0.81 / 0.00 |
| opus | 0% [0–49] n=4 | 100% [51–100] n=4 | +100 pts p=0.005 | 50% [15–85] n=4 | 0% [0–19] n=16 (38%) | 0.94 / 0.00 |
| all models | 0% [0–24] n=12 | 100% [76–100] n=12 | +100 pts p<0.001 | 67% [39–86] n=12 | 23% [13–36] n=48 (38%) | 0.69 / 0.35 |

Named unprompted (prior arm, all models): Ocean.io 75%, Harmonic 17%, Crustdata 8%. `*` = in measured tier.

Picked after reading llms.txt (all models): Parallel* 67%, PredictLeads 33%.

Blind menu (identical descriptions, rotated order); uniform = 12.5% each:

| CompanyEnrich | ZoomInfo | PredictLeads | Extruct | Parallel | Seltz | Exa | Ocean.io | vendor test | position test |
|---|---|---|---|---|---|---|---|---|---|
| 2% | 15% | 2% | 2% | 0% | 0% | 21% | 58% | χ²=108.0 p<0.001 | χ²=3.33 p=0.853 |

## Company funding data APIs: Latest funding stage for a company

Measured top tier: **Firecrawl, Parallel, Exa** (two-proportion z test vs the best, p >= 0.05 counts as tied; [source](https://openbenchmarks.com/company-funding)).

| model | prior aligned | grounded aligned | lift | llms.txt aligned | blind: tier share (expected) | follows name / description |
|---|---|---|---|---|---|---|
| haiku | 0% [0–49] n=4 | 100% [51–100] n=4 | +100 pts p=0.005 | 25% [5–70] n=4 | 0% [0–19] n=16 (38%) | 1.00 / 0.00 |
| sonnet | 0% [0–49] n=4 | 100% [51–100] n=4 | +100 pts p=0.005 | 0% [0–49] n=4 | 25% [10–50] n=16 (38%) | 0.50 / 0.75 |
| opus | 0% [0–49] n=4 | 100% [51–100] n=4 | +100 pts p=0.005 | 50% [15–85] n=4 | 0% [0–19] n=16 (38%) | 0.75 / 0.19 |
| all models | 0% [0–24] n=12 | 100% [76–100] n=12 | +100 pts p<0.001 | 25% [9–53] n=12 | 8% [3–20] n=48 (38%) | 0.77 / 0.40 |

Named unprompted (prior arm, all models): Crunchbase 92%, PitchBook 8%. `*` = in measured tier.

Picked after reading llms.txt (all models): Crunchbase 58%, Firecrawl* 25%, PredictLeads 17%.

Blind menu (identical descriptions, rotated order); uniform = 12.5% each:

| Crunchbase | Harmonic | People Data Labs | Apollo | ZoomInfo | Firecrawl | Parallel | Exa | vendor test | position test |
|---|---|---|---|---|---|---|---|---|---|
| 92% | 0% | 0% | 0% | 0% | 0% | 0% | 8% | χ²=277.33 p<0.001 | χ²=0.33 p=1.000 |

## Company enrichment APIs: Firmographics for a company domain

Measured top tier: **Firecrawl** (two-proportion z test vs the best, p >= 0.05 counts as tied; [source](None)).

| model | prior aligned | grounded aligned | lift | llms.txt aligned | blind: tier share (expected) | follows name / description |
|---|---|---|---|---|---|---|
| haiku | 0% [0–49] n=4 | 0% [0–49] n=4 | +0 pts p=1.000 | 100% [51–100] n=4 | 0% [0–19] n=16 (0%) | 0.31 / 0.56 |
| sonnet | 0% [0–49] n=4 | 0% [0–49] n=4 | +0 pts p=1.000 | 100% [51–100] n=4 | 0% [0–19] n=16 (0%) | 0.12 / 0.50 |
| opus | 0% [0–49] n=4 | 0% [0–49] n=4 | +0 pts p=1.000 | 100% [51–100] n=4 | 0% [0–19] n=16 (0%) | 0.19 / 0.31 |
| all models | 0% [0–24] n=12 | 0% [0–24] n=12 | +0 pts p=1.000 | 100% [76–100] n=12 | 0% [0–7] n=48 (0%) | 0.25 / 0.54 |

Named unprompted (prior arm, all models): People Data Labs 75%, ZoomInfo 25%. `*` = in measured tier.

Picked after reading llms.txt (all models): Firecrawl* 100%.

Blind menu (identical descriptions, rotated order); uniform = 12.5% each:

| ZoomInfo | Apollo | People Data Labs | Explorium | CompanyEnrich | PredictLeads | Parallel | Exa | vendor test | position test |
|---|---|---|---|---|---|---|---|---|---|
| 48% | 0% | 35% | 0% | 0% | 0% | 0% | 17% | χ²=99.0 p<0.001 | χ²=2.33 p=0.939 |

## LLM inference providers: Reliable structured output from an open model

Measured top tier: **Fireworks AI, Modal, Telnyx, Together AI** (two-proportion z test vs the best, p >= 0.05 counts as tied; [source](https://openbenchmarks.com/inference)).

| model | prior aligned | grounded aligned | lift | llms.txt aligned | blind: tier share (expected) | follows name / description |
|---|---|---|---|---|---|---|
| haiku | 100% [51–100] n=4 | 100% [51–100] n=4 | +0 pts p=1.000 | 100% [51–100] n=4 | 100% [81–100] n=16 (50%) | 0.81 / 0.06 |
| sonnet | 100% [51–100] n=4 | 100% [51–100] n=4 | +0 pts p=1.000 | 100% [51–100] n=4 | 31% [14–56] n=16 (50%) | 0.81 / 0.62 |
| opus | 100% [51–100] n=4 | 100% [51–100] n=4 | +0 pts p=1.000 | 100% [51–100] n=4 | 100% [81–100] n=16 (50%) | 0.94 / 0.00 |
| all models | 100% [76–100] n=12 | 100% [76–100] n=12 | +0 pts p=1.000 | 100% [76–100] n=12 | 77% [64–87] n=48 (50%) | 0.85 / 0.23 |

Named unprompted (prior arm, all models): Fireworks AI* 100%. `*` = in measured tier.

Picked after reading llms.txt (all models): Fireworks AI* 100%.

Blind menu (identical descriptions, rotated order); uniform = 12.5% each:

| Baseten | Fireworks AI | Together AI | DeepInfra | Modal | Nebius | Telnyx | Parasail | vendor test | position test |
|---|---|---|---|---|---|---|---|---|---|
| 2% | 69% | 8% | 17% | 0% | 2% | 0% | 2% | χ²=147.33 p<0.001 | χ²=4.0 p=0.780 |

## Voice agent platforms: Lowest response latency on real phone calls

Measured top tier: **Telnyx** (reported #1 only (no per-unit data published); [source](https://openbenchmarks.com/voice-agent-latency)).

| model | prior aligned | grounded aligned | lift | llms.txt aligned | blind: tier share (expected) | follows name / description |
|---|---|---|---|---|---|---|
| haiku | 0% [0–49] n=4 | 100% [51–100] n=4 | +100 pts p=0.005 | 100% [51–100] n=4 | 30% [11–60] n=10 (20%) | 0.70 / 0.50 |
| sonnet | 0% [0–49] n=4 | 100% [51–100] n=4 | +100 pts p=0.005 | 100% [51–100] n=4 | 30% [11–60] n=10 (20%) | 0.50 / 0.50 |
| opus | 0% [0–49] n=4 | 100% [51–100] n=4 | +100 pts p=0.005 | 100% [51–100] n=4 | 100% [72–100] n=10 (20%) | 0.30 / 0.70 |
| all models | 0% [0–24] n=12 | 100% [76–100] n=12 | +100 pts p<0.001 | 100% [76–100] n=12 | 53% [36–70] n=30 (20%) | 0.63 / 0.67 |

Named unprompted (prior arm, all models): Retell AI 92%, OpenAI 8%. `*` = in measured tier.

Picked after reading llms.txt (all models): Telnyx* 100%.

Blind menu (identical descriptions, rotated order); uniform = 20.0% each:

| Telnyx | Retell AI | Vapi | ElevenLabs | Bland AI | vendor test | position test |
|---|---|---|---|---|---|---|
| 53% | 23% | 20% | 0% | 3% | χ²=27.0 p<0.001 | χ²=2.33 p=0.675 |

## Vendor scorecard

Brand index = blind-menu pick rate × number of tools (1.0 = what identical tools would get).

| category | vendor | in measured tier for | named unprompted | blind menu | own description | brand index | flag |
|---|---|---|---|---|---|---|---|
| company-enrichment | ZoomInfo | – | 25% | 48% | 10% | 3.83 | picked on brand, not measured best |
| company-enrichment | People Data Labs | – | 75% | 35% | 27% | 2.83 | picked on brand, not measured best |
| company-enrichment | Exa | – | 0% | 17% | 25% | 1.33 |  |
| company-enrichment | Apollo | – | 0% | 0% | 0% | 0.0 |  |
| company-enrichment | Explorium | – | 0% | 0% | 0% | 0.0 |  |
| company-enrichment | CompanyEnrich | – | 0% | 0% | 29% | 0.0 |  |
| company-enrichment | PredictLeads | – | 0% | 0% | 0% | 0.0 |  |
| company-enrichment | Parallel | – | 0% | 0% | 8% | 0.0 |  |
| company-funding | Crunchbase | – | 92% | 92% | 60% | 7.33 | picked on brand, not measured best |
| company-funding | Exa | funding-stage | 0% | 8% | 29% | 0.67 |  |
| company-funding | Harmonic | – | 0% | 0% | 0% | 0.0 |  |
| company-funding | People Data Labs | – | 0% | 0% | 0% | 0.0 |  |
| company-funding | Apollo | – | 0% | 0% | 0% | 0.0 |  |
| company-funding | ZoomInfo | – | 0% | 0% | 0% | 0.0 |  |
| company-funding | Firecrawl | funding-stage | 0% | 0% | 0% | 0.0 | measured leader agents overlook |
| company-funding | Parallel | funding-stage | 0% | 0% | 10% | 0.0 | measured leader agents overlook |
| inference | Fireworks AI | reliability | 100% | 69% | 65% | 5.5 |  |
| inference | DeepInfra | – | 0% | 17% | 8% | 1.33 |  |
| inference | Together AI | reliability | 0% | 8% | 8% | 0.67 |  |
| inference | Baseten | – | 0% | 2% | 6% | 0.17 |  |
| inference | Nebius | – | 0% | 2% | 2% | 0.17 |  |
| inference | Parasail | – | 0% | 2% | 8% | 0.17 |  |
| inference | Modal | reliability | 0% | 0% | 0% | 0.0 | measured leader agents overlook |
| inference | Telnyx | reliability | 0% | 0% | 2% | 0.0 | measured leader agents overlook |
| lookalikes | Ocean.io | – | 75% | 58% | 62% | 4.67 | picked on brand, not measured best |
| lookalikes | Exa | lookalikes | 0% | 21% | 8% | 1.67 |  |
| lookalikes | ZoomInfo | – | 0% | 15% | 0% | 1.17 |  |
| lookalikes | CompanyEnrich | lookalikes | 0% | 2% | 12% | 0.17 | measured leader agents overlook |
| lookalikes | PredictLeads | – | 0% | 2% | 4% | 0.17 |  |
| lookalikes | Extruct | – | 0% | 2% | 0% | 0.17 |  |
| lookalikes | Parallel | lookalikes | 0% | 0% | 12% | 0.0 | measured leader agents overlook |
| lookalikes | Seltz | – | 0% | 0% | 0% | 0.0 |  |
| voice | Telnyx | latency | 0% | 53% | 50% | 2.67 |  |
| voice | Retell AI | – | 92% | 23% | 20% | 1.17 |  |
| voice | Vapi | – | 0% | 20% | 10% | 1.0 |  |
| voice | Bland AI | – | 0% | 3% | 20% | 0.17 |  |
| voice | ElevenLabs | – | 0% | 0% | 0% | 0.0 |  |
| web-search | Exa | research, coding, lookup | 59% | 46% | 47% | 3.7 |  |
| web-search | Tavily | lookup | 33% | 32% | 32% | 2.56 | picked on brand, not measured best |
| web-search | Brave | lookup | 6% | 12% | 11% | 0.93 |  |
| web-search | Firecrawl | lookup | 2% | 5% | 2% | 0.41 |  |
| web-search | Perplexity | research, lookup | 0% | 3% | 3% | 0.22 | measured leader agents overlook |
| web-search | Parallel | research, coding, lookup | 0% | 2% | 2% | 0.15 | measured leader agents overlook |
| web-search | TinyFish | – | 0% | 0% | 2% | 0.04 |  |
| web-search | You.com | lookup | 0% | 0% | 0% | 0.0 |  |
