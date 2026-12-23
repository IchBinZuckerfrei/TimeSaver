"""One-off fill of `duration` (contract length) for postings read before details.py asked for it.

The user approved this on 2026-12-23 as an exception to "each posting is read once". Claude does
not get the whole description again. It gets only the lines that could state a contract length,
plus the title, so the fill costs a small part of a full read. A posting with no such line gets ""
without a call. Rules are those of details.PROMPT's duration. Rerunning continues where the token
budget stopped it.

    python -m scraper.durations          # fetch descriptions, ask Claude, update details.json / jobs.json
    python -m scraper.durations --dry    # fetch and print the excerpt sizes; no Claude calls, no writes
"""
import json
import re
import sys
from concurrent.futures import ThreadPoolExecutor

from scraper import details, llm
from scraper.common import html_text, page_describe
from scraper.pending import _modules
from scraper.run import DATA

TEXTS = DATA.parent.parent.parent / ".cache" / "durations_texts.json"  # fetched descriptions, reused by a rerun

BATCH = 80     # postings per Claude call (excerpts are short)
WORKERS = 3
CAP = 700      # characters of excerpt per posting
# lines that can state how long a contract runs (English, French, Spanish, Portuguese)
CUE = re.compile(r"(?i)\b(duration|contract|appointment|assignment|period|fixed[- ]term|temporary|"
                 r"renewable|renewal|extension|extend|months?(?!-end)|weeks?|days|until|initial|ongoing|"
                 r"dur[ée]e|contrat|mois|duraci[óo]n|contrato|meses|plazo|dura[çc][ãa]o)\b")
STRONG = re.compile(r"(?i)\b(duration|contract|appointment|assignment|dur[ée]e|contrat|"
                    r"duraci[óo]n|contrato|dura[çc][ãa]o)\b")
EXPERIENCE = re.compile(r"(?i)exp[ée]rien")
# a length needs a number or one of these words; a short label line ("Contract duration") brings its value
LENGTH = re.compile(r"(?i)\d|\b(one|two|three|four|five|six|seven|eight|nine|ten|eleven|twelve|eighteen|"
                    r"twenty|thirty|un|une|deux|trois|quatre|douze|uno|dos|tres|cuatro|seis|doce|um|"
                    r"ongoing|on-going|open[- ]ended|indefinite|permanent|continuing|until further)\b")

PROMPT = """Below are excerpts from job postings of international organizations, each in a \
<posting id="..."> block: the title and only those lines of the description that might say how \
long the contract lasts. Return one entry per posting, with the same id:

- duration: how long the contract or assignment lasts, in short Simplified Chinese, exactly as the \
posting states it, with renewal or extension only if the posting says so, e.g. "1 年（可续）", \
"6 个月", "最长 11 个月", "364 天", "2 年（可延长）", "长期". Do not infer a length from the contract \
type, the grade or the title ("Fixed-term" or "Temporary" alone gives no length), nor from a \
schedule of deliverables or the length of a probation period; if the excerpt states no length, \
return "".

{postings}"""
SCHEMA = {
    "type": "object",
    "properties": {"postings": {"type": "array", "items": {
        "type": "object",
        "properties": {"id": {"type": "string"}, "duration": {"type": "string"}},
        "required": ["id", "duration"], "additionalProperties": False}}},
    "required": ["postings"], "additionalProperties": False,
}


def excerpt(text: str) -> str:
    """The lines (long ones split into sentences) that can state a contract length, strongest first;
    a short label line ("Contract duration") brings the line after it (its value)."""
    units = []
    for ln in (text or "").splitlines():
        ln = " ".join(ln.split())
        if ln:
            units += [ln] if len(ln) <= 220 else re.split(r"(?<=[.;:])\s+", ln)
    strong, weak = [], []
    for i, u in enumerate(units):
        if not CUE.search(u) or (EXPERIENCE.search(u) and not STRONG.search(u)):
            continue
        label = len(u) < 60 and STRONG.search(u) and i + 1 < len(units)
        if not (LENGTH.search(u) or label):
            continue
        part = u[:300] + (" " + units[i + 1][:120] if label else "")
        (strong if STRONG.search(u) else weak).append(part)
    out, n = [], 0
    for p in dict.fromkeys(strong + weak):
        if n + len(p) > CAP:
            break
        out.append(p)
        n += len(p) + 1
    return "\n".join(out)


def main(argv):
    dry = "--dry" in argv
    data = json.loads(DATA.read_text())
    cache = details.load()
    todo = [j for j in data["jobs"] if not j.get("duration") and "summary" in cache.get(j["id"], {})
            and not cache[j["id"]].get("na") and "duration" not in cache[j["id"]]]
    print(f"{len(todo)} postings read before contract length was asked for")

    # descriptions: most sources return them with the list, the rest through describe() / the page
    saved = json.loads(TEXTS.read_text()) if TEXTS.exists() else {}
    mods, fetched = _modules(), {}
    wanted = {j["id"] for j in todo if len(saved.get(j["id"], "")) < 300}

    def run(org):
        try:
            return {j["id"]: j for j in mods[org].fetch() if j["id"] in wanted}
        except Exception as e:
            print(f"{org}: fetch failed: {e}")
            return {}

    with ThreadPoolExecutor(max_workers=8) as pool:
        for part in pool.map(run, sorted({j["org"] for j in todo if j["id"] in wanted} & set(mods))):
            fetched.update(part)

    def text_of(j):
        if j["id"] not in wanted:
            return saved[j["id"]]
        f = fetched.get(j["id"], j)
        try:
            raw = f.get("description") or (getattr(mods.get(j["org"]), "describe", None) or page_describe)(f)
        except Exception:
            return ""
        return html_text(raw) if "<" in raw else raw

    with ThreadPoolExecutor(max_workers=6) as pool:
        texts = list(pool.map(text_of, todo))
    TEXTS.write_text(json.dumps({j["id"]: t for j, t in zip(todo, texts) if t}, ensure_ascii=False))
    ask, none, failed = [], [], 0
    for j, t in zip(todo, texts):
        if len(t) < 300:
            failed += 1  # left for a later run
        elif excerpt(t):
            ask.append((j, excerpt(t)))
        else:
            none.append(j)
    chars = sum(len(x) for _, x in ask)
    print(f"{len(ask)} with an excerpt ({chars:,} characters), {len(none)} with no line about it, "
          f"{failed} without a description")
    if dry:
        for j, x in ask[:5]:
            print(f"--- {j['id']} {j['title']}\n{x}")
        return

    got = {}
    for j in none:
        got[j["id"]] = ""
    batches = [ask[i:i + BATCH] for i in range(0, len(ask), BATCH)]

    def call(batch):
        if llm.stopped():
            return {}
        blocks = "\n\n".join(f'<posting id="{j["id"]}">\nTitle: {j["title"]}\n{x}\n</posting>'
                             for j, x in batch)
        try:
            reply = llm.ask_json(PROMPT.format(postings=blocks), SCHEMA, effort="low")
        except llm.Stopped:
            return {}
        except Exception as e:
            print(f"batch failed: {type(e).__name__}: {e}"[:300])
            return {}
        ids = {j["id"] for j, _ in batch}
        return {d["id"]: d["duration"].strip() for d in reply.get("postings", []) if d.get("id") in ids}

    with ThreadPoolExecutor(max_workers=WORKERS) as pool:
        for part in pool.map(call, batches):
            got.update(part)

    for jid, v in got.items():
        cache[jid] = dict(cache[jid], duration=v, v=details.VERSION)
    n = 0
    for j in data["jobs"]:
        if got.get(j["id"]) and not j.get("duration"):
            j["duration"] = got[j["id"]]
            n += 1
    details.CACHE.write_text(json.dumps(dict(sorted(cache.items())), ensure_ascii=False, indent=0))
    DATA.write_text(json.dumps(data, ensure_ascii=False, indent=1))
    left = len(todo) - len(got)
    print(f"{len(got)} filled ({n} with a stated length), {left} left for a rerun; "
          f"{llm.spent():,} tokens{'; ' + llm.stopped() if llm.stopped() else ''}")


if __name__ == "__main__":
    main(sys.argv[1:])
