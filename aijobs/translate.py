"""Chinese translations of job titles, cached in docs/data/zh.json ({original title: 中文}).

Only titles missing from the cache are sent to Claude, so each title is translated once.
Claude is reached through the local `claude` CLI (scraper/llm.py, shared with the international-
organization tab); without it, new titles stay
untranslated.
"""
import json
import re
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

from scraper import llm

CACHE = Path(__file__).resolve().parent.parent / "docs" / "ai" / "data" / "zh.json"
BATCH = 80
WORKERS = 4

PROMPT = """Translate these job titles from technology companies and AI labs into concise Simplified \
Chinese as used on Chinese tech job boards (titles are mostly English, a few Japanese or other \
languages). Keep company, product and team names (e.g. Gemini, Copilot, AWS, Siri, DeepMind, \
Claude, ChatGPT), level codes (II, L5, ICT4, Staff, Principal may be translated as 资深/首席 etc.) \
and acronyms (ML, LLM, TPM, PMT, GTM, SA) as they are; translate the role, field and location \
words. Return one translation per input index.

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


def _translate_batch(titles: list) -> dict:
    items = "\n".join(f"{i}. {t}" for i, t in enumerate(titles))
    reply = llm.ask_json(PROMPT.format(items=items), SCHEMA, effort="low")
    out = {}
    for t in reply["translations"]:
        if 0 <= t["i"] < len(titles) and t["zh"].strip():
            out[titles[t["i"]]] = t["zh"].strip()
    return out


def update(titles, prune: bool = True) -> dict:
    """Translate titles missing from the cache, save, and return the full cache. prune: drop the
    titles not given (closed postings); False for a partial run (scraper.retry), which gives only some."""
    titles = list(titles)
    cache = load()
    # titles already in Chinese (ByteDance China, Tencent) need none; run.py leaves title_zh empty
    missing = sorted({t for t in titles if t and t not in cache and not re.search(r"[\u4e00-\u9fff]", t)})
    if missing and llm.available():
        def work(batch):
            if llm.stopped():
                return {}
            try:
                return _translate_batch(batch)
            except llm.Stopped:  # budget spent or Claude unavailable: the rest waits for the next run
                return {}
            except Exception as e:  # the rest is retried next run
                print(f"translate: batch failed: {type(e).__name__}: {e}"[:300])
                return {}

        batches = [missing[i:i + BATCH] for i in range(0, len(missing), BATCH)]
        with ThreadPoolExecutor(max_workers=WORKERS) as pool:
            got = [d for part in pool.map(work, batches) for d in part.items()]
        cache.update(got)
        print(f"translate: {len(got)} of {len(missing)} new titles translated"
              + (f"; stopped: {llm.stopped()}" if llm.stopped() else ""))
    elif missing:
        print(f"translate: {len(missing)} titles untranslated (claude CLI not found)")
    live = set(titles)
    cache = {k: v for k, v in sorted(cache.items()) if k in live or not prune}  # drop closed postings
    CACHE.write_text(json.dumps(cache, ensure_ascii=False, indent=0))
    return cache
