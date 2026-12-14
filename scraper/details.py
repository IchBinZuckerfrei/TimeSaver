"""Per-job extras from the job description, cached in docs/data/details.json:
    {job id: {"yoe": "工作经验要求 as stated in the JD, else ''", "summary": "两句话中文概述"}}

Each posting is processed once. The description comes from job["description"] when the source
returned it with the list, else from the source module's describe(job), else the posting page.
Needs ANTHROPIC_API_KEY; without it nothing new is added.
"""
import json
import os
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

from scraper.common import html_text, page_describe

CACHE = Path(__file__).resolve().parent.parent / "docs" / "data" / "details.json"
MODEL = os.environ.get("CLAUDE_MODEL", "claude-haiku-5-5")
MAX_PER_RUN = 2000    # a large first backlog is spread over a few daily runs
MAX_CHARS = 15000     # long JDs: the requirements are usually within the first pages
MAX_TRIES = 3         # postings whose description can't be fetched are retried on later runs

PROMPT = """Below is a job posting. Extract two things, in Simplified Chinese:

1. yoe: the work-experience requirement exactly as the posting states it (number of years, and the \
degree it is tied to if the posting ties it to one), e.g. "至少 7 年（硕士）；学士学位需 9 年". \
Use ONLY what this text says. If it does not state a number of years of experience, return "" — \
do not infer it from the grade/level, the title, or general knowledge.
2. summary: exactly two short sentences on what the person in this role mainly does \
(core responsibilities and focus), not the organization's background or application process.

<posting>
Title: {title}
Organization: {org}
{text}
</posting>"""

SCHEMA = {
    "type": "object",
    "properties": {"yoe": {"type": "string"}, "summary": {"type": "string"}},
    "required": ["yoe", "summary"],
    "additionalProperties": False,
}


def load() -> dict:
    return json.loads(CACHE.read_text()) if CACHE.exists() else {}


def _description(job, describe) -> str:
    raw = job.get("description") or (describe or page_describe)(job)
    text = html_text(raw) if "<" in raw else raw
    return text[:MAX_CHARS]


def _extract(client, job, text) -> dict:
    response = client.messages.create(
        model=MODEL,
        max_tokens=2000,
        output_config={"effort": "low", "format": {"type": "json_schema", "schema": SCHEMA}},
        messages=[{"role": "user", "content": PROMPT.format(
            title=job["title"], org=job["org"], text=text)}],
    )
    if response.stop_reason in ("refusal", "max_tokens"):
        raise ValueError(f"stopped: {response.stop_reason}")
    d = json.loads(next(b.text for b in response.content if b.type == "text"))
    return {"yoe": d["yoe"].strip(), "summary": d["summary"].strip()}


def update(jobs: list, describers: dict) -> dict:
    """describers: org -> describe(job) or None. Pops job["description"] from every job."""
    cache = load()
    todo = [j for j in jobs if "summary" not in cache.get(j["id"], {})
            and cache.get(j["id"], {}).get("tries", 0) < MAX_TRIES]
    if todo and os.environ.get("ANTHROPIC_API_KEY"):
        import anthropic

        client = anthropic.Anthropic()

        def work(j):
            try:
                text = _description(j, describers.get(j["org"]))
                if len(text) < 300:
                    raise ValueError("description not available")
                return j["id"], _extract(client, j, text), None
            except Exception as e:  # one posting must not stop the rest
                return j["id"], None, f"{type(e).__name__}: {e}"[:200]

        with ThreadPoolExecutor(max_workers=6) as pool:
            results = list(pool.map(work, todo[:MAX_PER_RUN]))
        failed = 0
        for jid, d, err in results:
            if d:
                cache[jid] = d
            else:
                failed += 1
                cache[jid] = {"tries": cache.get(jid, {}).get("tries", 0) + 1, "error": err}
        print(f"details: {len(results) - failed} new, {failed} failed, "
              f"{max(0, len(todo) - MAX_PER_RUN)} left for later runs")
    elif todo:
        print(f"details: {len(todo)} postings without summary (ANTHROPIC_API_KEY not set)")
    for j in jobs:
        j.pop("description", None)
    live = {j["id"] for j in jobs}
    cache = {k: v for k, v in sorted(cache.items()) if k in live}  # drop closed postings
    CACHE.write_text(json.dumps(cache, ensure_ascii=False, indent=0))
    return cache
