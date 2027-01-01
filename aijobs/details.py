"""Per-job extras from the job description, cached in docs/data/details.json:
    {job id: {"yoe": "工作经验要求 as stated in the JD, else ''", "summary": "两句话中文概述",
              "location": ..., "deadline": ..., "salary": ...,  # as stated in the JD, else ''
              "degree": "博士（优先）；硕士或同等经验（必需）",     # as stated in the JD, else ''
              "lang_req": "日语", "nationality": "须为美国公民",   # as stated in the JD, else ''
              "posting_lang": "英语",   # the language the JD is written in
              "v": 2}}

location / deadline / salary only fill fields the scraper left empty (see merge()). Entries from an
older VERSION (before newer fields existed) are read once more; their yoe/summary are kept.
Same design as scraper/details.py (international organizations); the fields here suit
technology-company postings. Claude is reached through scraper/llm.py.
Postings whose description can't be fetched get {"na": True} after MAX_TRIES runs. When the run's
token budget is spent or Claude is unavailable (llm.Stopped), the rest waits for the next run
without counting a try (as in scraper/details.py).

The description comes from job["description"] when the source returned it with the list, else from
the source module's describe(job), else the posting page. Claude is reached through the local
`claude` CLI (scraper/llm.py); without it nothing new is added.
"""
import json
import re
from collections import Counter
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

from aijobs import roles
from scraper import llm
from scraper.common import html_text, impossible_deadline, page_describe

CACHE = Path(__file__).resolve().parent.parent / "docs" / "ai" / "data" / "details.json"
VERSION = 2  # 2: lang_req, nationality, posting_lang (the user's rules of 2026-12-28)
FILL = ("location", "deadline", "salary")  # used only where the scraper left the job's field empty
READ = FILL + ("degree", "lang_req", "nationality", "posting_lang")  # read from the JD besides yoe / summary
MAX_PER_RUN = 400     # postings per run (keeps a run well under daily.TIME_LIMIT); the rest waits
MAX_TRIES = 3         # runs that may fail on a posting before it is given up
BATCH = 10            # postings per Claude call
MIN_TEXT = 300        # characters of JD below which a page is taken as having none ...
MIN_TEXT_ZH = 100     # ... Chinese JDs (ByteDance China, Tencent) say as much in far fewer
WORKERS = 4           # Claude calls at a time
YEARS = re.compile(r"\b(years?|yrs?)\b|\$|€|£|salary|pay range|compensation|citizen|nationals?\b|nationalit|"
                   r"clearance|ITAR|export control|U\.S\. person|ph\.?d|doctora|postdoc|language|fluen|proficien|"
                   r"native|bilingual", re.I)  # lines kept from a long JD's tail
DATE = re.compile(r"^\d{4}-\d{2}-\d{2}$")

PROMPT = """Below are job postings from technology companies and AI labs, each in a \
<posting id="..."> block. Return one entry per posting, with the same id:

- yoe: the work-experience requirement in Simplified Chinese, exactly as the posting states it \
(number of years, and the degree it is tied to if the posting ties it to one), e.g. \
"至少 5 年（学士）；硕士需 3 年；博士可免". Use ONLY what that posting says. If it does not state a \
number of years of experience, return "" — do not infer it from the level, the title, or general \
knowledge.
- summary: exactly two short sentences in Simplified Chinese on what the person in this role \
mainly does (core responsibilities and focus), not the company's background or the application \
process.
- location: the work location(s) as the posting states them (city and country, or "Remote"), else "".
- deadline: the application deadline the posting states, as YYYY-MM-DD, else "".
- salary: the pay range the posting states, with currency and period, e.g. "$200,000–$300,000/年" \
or "£95,000–£130,000/年"; if it gives ranges for several locations, the first one followed by \
"（美国其他地区不同）" or similar in Chinese. If the posting states the role is unpaid (a volunteer \
position, no salary or compensation; a stipend or allowance is pay), return "无薪". "" if the posting \
states no pay.
- degree: the education requirement in Simplified Chinese, exactly as the posting states it, \
saying which degree is required and which is preferred, e.g. "博士（优先）；学士或同等经验（必需）", \
"博士，或硕士加 4 年以上相关经验（必需）" — keep any alternative the posting accepts instead of a \
doctorate (a Master's, a Bachelor's, equivalent experience) in the same clause as the doctorate, \
"计算机、数学或物理等专业硕士及以上（必需）", "博士后研究经验（必需）". If the posting states no education \
requirement, return "" — do not infer it from the title or general knowledge.
- lang_req: only the languages other than English that the posting REQUIRES (not those it calls \
desirable, an advantage or a plus), in short Simplified Chinese, e.g. "日语", "法语和阿拉伯语", \
"法语或西班牙语". Return "" if the posting requires no language besides English, also when English \
alone meets the requirement.
- nationality: only when the posting restricts who may apply by nationality or citizenship (e.g. \
"open to nationals of Uganda only", "JPO programme for Dutch nationals", "must be a U.S. citizen", \
"requires an active U.S. security clearance" (only citizens can hold one), "must be a U.S. person under \
ITAR"), that restriction in short Simplified Chinese, e.g. "仅限乌干达国籍", "仅限荷兰国籍（JPO）", \
"须为美国公民", "须持美国安全许可（仅限美国公民）", "须为 ITAR 美国人员（美国公民或永久居民）". Return "" \
when anyone may apply: encouraging some nationalities (e.g. "nationals of non- or under-represented \
member states are encouraged"), requiring a work permit, legal residence or the right to work in a \
country, or a background check is not a nationality restriction.
- posting_lang: the language the posting itself is written in, in Simplified Chinese ("英语", "法语", \
"西班牙语", "葡萄牙语", "中文", "德语", "日语", …); for a posting written in two languages, both, \
e.g. "英语和法语".

Every field must come only from that posting's own text.

{postings}"""

SCHEMA = {
    "type": "object",
    "properties": {"postings": {"type": "array", "items": {
        "type": "object",
        "properties": {k: {"type": "string"} for k in ("id", "yoe", "summary") + READ},
        "required": ["id", "yoe", "summary", *READ],
        "additionalProperties": False}}},
    "required": ["postings"],
    "additionalProperties": False,
}


def load() -> dict:
    return json.loads(CACHE.read_text()) if CACHE.exists() else {}


def key_text(text: str, head: int = 9000, extra: int = 3000) -> str:
    """The start of the description (role and duties) plus every later line that mentions years."""
    if len(text) <= head + extra:
        return text
    start = text[:head]
    years = [ln for ln in text[head:].splitlines() if YEARS.search(ln)]
    return start + "\n[…]\n" + "\n".join(years)[:extra]


def needs(job: dict, entry: dict) -> str:
    """'full' = no summary yet, 'fill' = read before VERSION added fields (keep its summary), '' = done."""
    if entry.get("tries", 0) >= MAX_TRIES:
        return ""
    if "summary" not in entry:
        return "full"
    if entry.get("v", 1) < VERSION and not entry.get("na"):
        return "fill"
    return ""


def clean(d: dict) -> dict:
    """A model or hand-written entry -> the cached form."""
    out = {"yoe": (d.get("yoe") or "").strip(), "summary": (d.get("summary") or "").strip()}
    for k in READ:
        v = (d.get(k) or "").strip()
        if k == "deadline" and not DATE.match(v):
            v = ""
        out[k] = v
    out["v"] = VERSION
    return out


def merge(job: dict, entry: dict) -> None:
    """Copy a cache entry onto a job; scraped location/deadline/salary win over the JD's."""
    job["yoe"] = entry.get("yoe", "")
    job["summary"] = entry.get("summary", "")
    # read, but nothing to summarize (a talent page, an empty JD): done, as "no description"; tried and
    # not read yet (the site refused, throttled or failed): jd_wait, which the site's reminder leaves out
    job["no_jd"] = bool(entry.get("na")) or ("summary" in entry and not entry["summary"])
    if entry and "summary" not in entry:
        job["jd_wait"] = True
    else:
        job.pop("jd_wait", None)
    for k in ("degree", "lang_req", "nationality", "posting_lang"):
        job[k] = entry.get(k, "")
    if entry.get("no_sponsor"):  # read from the JD when it was read (roles.NO_SPONSOR)
        job["no_sponsor"] = True
    for k in FILL:
        if not job.get(k) and entry.get(k):
            job[k] = entry[k]
    impossible_deadline(job)


def _description(job, describe, flags=None) -> str:
    raw = job.get("description") or (describe or page_describe)(job)
    full = html_text(raw) if "<" in raw else raw
    if flags is not None:  # the whole JD: the visa line often sits past key_text's cut
        flags[job["id"]] = roles.no_sponsorship(full)
    return key_text(full)


def _ask(batch) -> dict:
    """batch: [(job, text)] -> {id: entry}."""
    blocks = "\n\n".join(f'<posting id="{j["id"]}">\nTitle: {j["title"]}\nCompany: {j["org"]}\n'
                         f"{t}\n</posting>" for j, t in batch)
    reply = llm.ask_json(PROMPT.format(postings=blocks), SCHEMA)
    wanted = {j["id"] for j, _ in batch}
    return {d["id"]: clean(d) for d in reply["postings"] if d.get("id") in wanted}


def update(jobs: list, describers: dict, prune: bool = True) -> dict:
    """describers: org -> describe(job) or None. Pops job["description"] from every job.
    prune: drop the cache entries of jobs not given (closed postings); False for a partial run
    (scraper.retry), which gives only some."""
    cache = load()
    pending = [j for j in jobs if needs(j, cache.get(j["id"], {}))]
    # smaller backlogs first (2026-12-31): a company that brings thousands of new postings (JPMorgan, IBM)
    # doesn't hold up the handful of a foundation or think tank added the same day
    size = Counter(j["org"] for j in pending)
    todo = sorted(pending, key=lambda j: size[j["org"]])[:MAX_PER_RUN]
    if todo and llm.available() and not llm.stopped():
        sponsor = {}  # id -> the JD says no visa sponsorship (roles.NO_SPONSOR)

        def fetch(j):
            try:
                return j, _description(j, describers.get(j["org"]), sponsor), None
            except Exception as e:  # one posting must not stop the rest
                return j, "", f"{type(e).__name__}: {e}"[:200]

        with ThreadPoolExecutor(max_workers=8) as pool:
            fetched = list(pool.map(fetch, todo))

        def failed(j, err, no_text):
            old = cache.get(j["id"], {})
            if "summary" in old:  # a 'fill' read: keep what we have, don't ask again
                cache[j["id"]] = dict(old, v=VERSION)
                return
            tries = old.get("tries", 0) + 1
            if tries >= MAX_TRIES and no_text:  # shown on the site as "no description"
                cache[j["id"]] = {"yoe": "", "summary": "", "na": True}
            else:
                cache[j["id"]] = {"tries": tries, "error": err}

        ready = []
        for j, text, err in fetched:
            if len(text) >= (MIN_TEXT_ZH if re.search(r"[\u4e00-\u9fff]{20}", text) else MIN_TEXT):
                ready.append((j, text))
            else:
                failed(j, err or "description not available", True)
        batches = [ready[i:i + BATCH] for i in range(0, len(ready), BATCH)]

        def ask(batch):
            if llm.stopped():
                return batch, None, None
            try:
                return batch, _ask(batch), None
            except llm.Stopped:
                return batch, None, None
            except Exception as e:
                return batch, {}, f"{type(e).__name__}: {e}"[:200]

        n_new = n_fill = n_failed = n_held = 0
        with ThreadPoolExecutor(max_workers=WORKERS) as pool:
            for batch, got, err in pool.map(ask, batches):
                if got is None:  # not sent: budget spent or Claude unavailable; no try counted
                    n_held += len(batch)
                    continue
                if err:
                    print(f"details: batch failed: {err}")
                for j, _ in batch:
                    d = got.get(j["id"])
                    old = cache.get(j["id"], {})
                    if not d:
                        n_failed += 1
                        if err and "summary" in old:
                            continue  # Claude call failed on a 'fill' read: try again next run
                        failed(j, err or "missing from reply", False)
                    elif "summary" in old:  # 'fill': keep the yoe/summary already shown
                        cache[j["id"]] = dict(d, yoe=old.get("yoe", ""), summary=old["summary"])
                        n_fill += 1
                    else:
                        cache[j["id"]] = d
                        n_new += 1
                    if d and sponsor.get(j["id"]):
                        cache[j["id"]]["no_sponsor"] = True
        left = sum(1 for j in jobs if needs(j, cache.get(j["id"], {})))
        print(f"details: {n_new} new, {n_fill} re-read for newer fields, {n_failed} failed, "
              f"{len(todo) - len(ready)} without a description; {left} left for later runs")
        if n_held:
            print(f"details: {n_held} not sent: {llm.stopped()}")
    elif todo:
        print(f"details: {len(todo)} postings to read ({llm.stopped() or 'claude CLI not found'})")
    for j in jobs:
        j.pop("description", None)
    live = {j["id"] for j in jobs}
    cache = {k: v for k, v in sorted(cache.items()) if k in live or not prune}  # drop closed postings
    CACHE.write_text(json.dumps(cache, ensure_ascii=False, indent=0))
    return cache
