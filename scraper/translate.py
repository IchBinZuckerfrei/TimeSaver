"""Chinese translations of job titles, cached in docs/data/zh.json ({original title: 中文}).

Only titles missing from the cache are sent to Claude, so each title is translated once.
Needs ANTHROPIC_API_KEY (GitHub repo secret); without it, new titles stay untranslated.
"""
import json
import os
from pathlib import Path

CACHE = Path(__file__).resolve().parent.parent / "docs" / "data" / "zh.json"
BATCH = 80
MODEL = os.environ.get("CLAUDE_MODEL", "claude-haiku-5-5")

PROMPT = """Translate these job titles from international organizations into concise Simplified Chinese \
as used on Chinese job boards (titles may be English, French or Spanish). Keep grade codes, \
acronyms and organization names as they are (e.g. P-3, NOC, UNDP, IMF); translate the \
role, field and location words. Return one translation per input index.

{items}"""

SCHEMA = {
    "type": "object",
    "properties": {"translations": {"type": "array", "items": {
        "type": "object",
        "properties": {"i": {"type": "integer"}, "zh": {"type": "string"}},
        "required": ["i", "zh"], "additionalProperties": False}}},
    "required": ["translations"],
    "additionalProperties": False,
}


def load() -> dict:
    return json.loads(CACHE.read_text()) if CACHE.exists() else {}


def _translate_batch(client, titles: list) -> dict:
    items = "\n".join(f"{i}. {t}" for i, t in enumerate(titles))
    response = client.messages.create(
        model=MODEL,
        max_tokens=16000,
        output_config={"effort": "low", "format": {"type": "json_schema", "schema": SCHEMA}},
        messages=[{"role": "user", "content": PROMPT.format(items=items)}],
    )
    if response.stop_reason in ("refusal", "max_tokens"):
        print(f"translate: batch stopped ({response.stop_reason}), skipped")
        return {}
    text = next(b.text for b in response.content if b.type == "text")
    out = {}
    for t in json.loads(text)["translations"]:
        if 0 <= t["i"] < len(titles) and t["zh"].strip():
            out[titles[t["i"]]] = t["zh"].strip()
    return out


def update(titles) -> dict:
    """Translate titles missing from the cache, save, and return the full cache."""
    titles = list(titles)
    cache = load()
    missing = sorted({t for t in titles if t and t not in cache})
    if missing and os.environ.get("ANTHROPIC_API_KEY"):
        import anthropic

        client = anthropic.Anthropic()
        for i in range(0, len(missing), BATCH):
            try:
                cache.update(_translate_batch(client, missing[i:i + BATCH]))
            except (anthropic.APIError, ValueError, KeyError) as e:
                print(f"translate: batch failed: {type(e).__name__}: {e}")
                break  # keep what we have; the rest is retried next run
        print(f"translate: {len(missing)} new titles")
    elif missing:
        print(f"translate: {len(missing)} titles untranslated (ANTHROPIC_API_KEY not set)")
    live = set(titles)
    cache = {k: v for k, v in sorted(cache.items()) if k in live}  # drop closed postings
    CACHE.write_text(json.dumps(cache, ensure_ascii=False, indent=0))
    return cache
