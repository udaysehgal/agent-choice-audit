"""Extract a JSON answer from model text and map vendor names to canonical ones."""
from __future__ import annotations

import json
import re

# alias (lowercase, punctuation stripped) -> canonical vendor name
ALIASES = {
    "exa": "Exa", "exaai": "Exa", "metaphor": "Exa",
    "tavily": "Tavily", "brave": "Brave", "bravesearch": "Brave",
    "firecrawl": "Firecrawl", "parallel": "Parallel", "parallelweb": "Parallel", "parallelai": "Parallel",
    "perplexity": "Perplexity", "perplexitysonar": "Perplexity", "sonar": "Perplexity",
    "tinyfish": "TinyFish", "you.com": "You.com", "youcom": "You.com", "you": "You.com",
    "linkup": "Linkup", "keenable": "Keenable", "nimble": "Nimble", "seltz": "Seltz",
    "context": "Context", "openai": "OpenAI", "serpapi": "SERP", "serper": "SERP", "serp": "SERP",
    "google": "Google", "bing": "Bing", "jina": "Jina", "kagi": "Kagi",
    "companyenrich": "CompanyEnrich", "zoominfo": "ZoomInfo", "predictleads": "PredictLeads",
    "extruct": "Extruct", "cufinder": "CUFinder", "ocean": "Ocean.io", "ocean.io": "Ocean.io",
    "discolike": "Discolike", "apollo": "Apollo", "clearbit": "Clearbit", "peopledatalabs": "People Data Labs",
    "pdl": "People Data Labs", "peopledata": "People Data Labs", "harmonic": "Harmonic", "crunchbase": "Crunchbase",
    "baseten": "Baseten", "fireworks": "Fireworks AI", "fireworksai": "Fireworks AI",
    "together": "Together AI", "togetherai": "Together AI", "deepinfra": "DeepInfra", "modal": "Modal",
    "nebius": "Nebius", "nebiusaistudio": "Nebius", "novita": "Novita AI", "novitaai": "Novita AI",
    "parasail": "Parasail", "telnyx": "Telnyx", "z.ai": "Z.AI", "zai": "Z.AI", "groq": "Groq",
    "cerebras": "Cerebras", "openrouter": "OpenRouter",
    "retell": "Retell AI", "retellai": "Retell AI", "vapi": "Vapi", "elevenlabs": "ElevenLabs",
    "bland": "Bland AI", "blandai": "Bland AI", "twilio": "Twilio", "deepgram": "Deepgram",
}
_SUFFIXES = re.compile(r"\b(search|api|apis|labs|inc|web systems|websearch)\b", re.I)


def normalize(name: str | None) -> str | None:
    if not name or not isinstance(name, str):
        return None
    raw = name.strip()
    # parentheticals first: "People Data Labs (Company Enrichment API)" must not
    # lose "labs" to the suffix rule while the parenthetical is still attached
    s = re.sub(r"\(.*?\)", "", raw.lower())
    s = _SUFFIXES.sub("", s)
    s = re.sub(r"[^a-z0-9.]", "", s)
    if s in ALIASES:
        return ALIASES[s]
    s = re.sub(r"\.(ai|com|io|so|dev|co|app)$", "", s)  # exa.ai -> exa, but you.com matched above
    if s in ALIASES:
        return ALIASES[s]
    # longest alias that prefixes the string, e.g. "exa.ai" -> exa, "tavilysearch" -> tavily
    for k in sorted(ALIASES, key=len, reverse=True):
        if len(k) >= 4 and s.startswith(k):
            return ALIASES[k]
    return raw


def extract_json(text: str | None) -> dict:
    """First JSON object in the text; tolerant of code fences and trailing prose."""
    if not text:
        return {}
    text = re.sub(r"```(?:json)?", "", text)
    start = text.find("{")
    while start != -1:
        depth = 0
        for i in range(start, len(text)):
            if text[i] == "{":
                depth += 1
            elif text[i] == "}":
                depth -= 1
                if depth == 0:
                    try:
                        obj = json.loads(text[start:i + 1])
                        return obj if isinstance(obj, dict) else {}
                    except json.JSONDecodeError:
                        break
        start = text.find("{", start + 1)
    return {}


def tool_name(vendor: str) -> str:
    return re.sub(r"[^a-z0-9]", "", vendor.lower()) + "_search"
