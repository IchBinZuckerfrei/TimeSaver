"""How technical a research posting's core work is, cached in docs/ai/data/depth.json ({job id:
"technical" | "general"}).

The user's rule of 2026-12-31: research roles whose core work is too technical for them (algorithms,
model training, lab science; 「太 technical 的我做不了，比如算法，但是 general research 还可以」) are left
out, general research stays. Only research-track postings (roles.track) with a summary are sent to
Claude, title plus the two-sentence summary details.py wrote (no JD re-read), once each, through the
local `claude` CLI (scraper/llm.py); without it they wait and stay listed.
"""
import json
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

from scraper import llm

CACHE = Path(__file__).resolve().parent.parent / "docs" / "ai" / "data" / "depth.json"
BATCH = 40
WORKERS = 4

PROMPT = """Below are research and scientist job postings from technology companies and AI labs, each \
with its title and a two-sentence Simplified Chinese summary of the core work. The reader is a \
generalist researcher (policy, social science, analysis) who does not design algorithms, train or \
build models, write production code or do laboratory science. Classify each posting by its main \
responsibilities:

- technical: hands-on technical research or development is the core work: designing, training, \
fine-tuning or improving ML models or algorithms; reinforcement learning, generative image / video / \
audio / 3D models, multimodal or speech models; building training, inference, evaluation or other \
ML systems and tooling in code; robotics, controls, simulation or computer vision; optimization, \
forecasting or statistical models built and deployed as software; security vulnerability research, \
exploitation, malware analysis or detection engineering; natural-science work (biology, chemistry, \
physics, materials, quantum, medicine), in the lab or computational.
- general: research a generalist can do: policy, governance, legal or regulatory research; social \
science, economics or impact research with surveys, interviews, experiments and data analysis; user / \
UX, customer, market or industry research; forecasting, strategy or risk assessment written up for \
decisions; research operations, coordination, partnerships, grants, editing and writing; deciding \
what to measure and judging model behaviour (evaluation or benchmark design, red-teaming by prompting) \
when building models or software is not the core.

When a posting mixes both, decide by what most of the work is. Return one entry per input index.

{items}"""

SCHEMA = {
    "type": "object",
    "properties": {"postings": {"type": "array", "items": {
        "type": "object",
        "properties": {"i": {"type": "integer"},
                       "depth": {"type": "string", "enum": ["technical", "general"]}},
        "required": ["i", "depth"], "additionalProperties": False}}},
    "required": ["postings"],
    "additionalProperties": False,
}


def load() -> dict:
    return json.loads(CACHE.read_text()) if CACHE.exists() else {}


def candidate(j: dict) -> bool:
    return j.get("track") == "research" and bool(j.get("summary"))


def _ask(batch: list) -> dict:
    items = "\n".join(f'{i}. {j["title"]} ({j["org"]}): {j["summary"]}' for i, j in enumerate(batch))
    reply = llm.ask_json(PROMPT.format(items=items), SCHEMA)
    return {batch[d["i"]]["id"]: d["depth"] for d in reply["postings"]
            if isinstance(d.get("i"), int) and 0 <= d["i"] < len(batch)}


def update(jobs: list, prune: bool = True) -> dict:
    """Classify the research postings missing from the cache, save, and return the full cache. prune: drop
    the entries of jobs not given (closed postings); False for a partial run (scraper.retry)."""
    jobs = list(jobs)
    cache = load()
    missing = [j for j in jobs if candidate(j) and j["id"] not in cache]
    if missing and llm.available():
        def work(batch):
            if llm.stopped():
                return {}
            try:
                return _ask(batch)
            except llm.Stopped:  # budget spent or Claude unavailable: the rest waits for the next run
                return {}
            except Exception as e:  # the rest is retried next run
                print(f"depth: batch failed: {type(e).__name__}: {e}"[:300])
                return {}

        batches = [missing[i:i + BATCH] for i in range(0, len(missing), BATCH)]
        with ThreadPoolExecutor(max_workers=WORKERS) as pool:
            got = [d for part in pool.map(work, batches) for d in part.items()]
        cache.update(got)
        print(f"depth: {len(got)} of {len(missing)} research postings classified"
              + (f"; stopped: {llm.stopped()}" if llm.stopped() else ""))
    live = {j["id"] for j in jobs}
    cache = {k: v for k, v in sorted(cache.items()) if k in live or not prune}
    CACHE.write_text(json.dumps(cache, ensure_ascii=False, indent=0))
    return cache
