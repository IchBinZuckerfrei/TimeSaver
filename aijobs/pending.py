"""Hand-off for filling in summaries / experience / title translations without an API key:
Claude Code (or a person) writes them, this module moves the data in and out.

    python -m aijobs.pending export [--size 60]
        Finds postings in docs/ai/data/jobs.json without a summary and titles without a Chinese
        translation, fetches their descriptions, and writes work files to .cache/pending-ai/:
          jobs_NN.json    [{"id", "org", "title", "text"}]   (text trimmed to the useful parts)
          titles.json     ["untranslated title", ...]
    Write results next to them, then:
    python -m aijobs.pending apply
        Merges every out_*.json ({id: {"yoe", "summary", "location", "deadline", "salary",
        "degree"}}) and
        zh_*.json ({title: "中文"}) into docs/ai/data/details.json / zh.json and updates jobs.json in place.

The scheduled run (aijobs.daily) does all of this through the local `claude` CLI; this module is the
manual fallback. Rules for out_*.json are details.PROMPT's: yoe only as stated in the text, else "";
summary = two short Simplified Chinese sentences on what the role mainly does; location / deadline
(YYYY-MM-DD) / salary / degree (Chinese, required vs. preferred) as the posting states them, else "".
"""
import importlib
import re
import json
import pkgutil
import sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

from aijobs import details, sources, translate
from aijobs.details import key_text
from aijobs.run import DATA
from scraper.common import html_text, page_describe

WORK = Path(__file__).resolve().parent.parent / ".cache" / "pending-ai"
def _modules():
    out = {}
    for m in pkgutil.iter_modules(sources.__path__):
        mod = importlib.import_module(f"aijobs.sources.{m.name}")
        out[mod.ORG] = mod
    return out


def export(size: int = 60):
    jobs = json.loads(DATA.read_text())["jobs"]
    cache = details.load()
    todo = [j for j in jobs if details.needs(j, cache.get(j["id"], {}))]
    # titles already in Chinese need none, as in translate.py
    titles = sorted({j["title"] for j in jobs if not re.search(r"[\u4e00-\u9fff]", j["title"])} - set(translate.load()))
    print(f"{len(todo)} postings need a summary, {len(titles)} titles need a translation")

    # descriptions mostly come with fetch(); re-run only the sources that have pending postings
    mods = _modules()
    wanted = {j["id"] for j in todo}
    fetched = {}

    def run(org):
        try:
            return {j["id"]: j for j in mods[org].fetch() if j["id"] in wanted}
        except Exception as e:
            print(f"{org}: fetch failed: {e}")
            return {}

    with ThreadPoolExecutor(max_workers=8) as pool:
        for part in pool.map(run, sorted({j["org"] for j in todo} & set(mods))):
            fetched.update(part)

    def text_of(j):
        f = fetched.get(j["id"], j)
        try:
            raw = f.get("description") or (getattr(mods.get(j["org"]), "describe", None) or page_describe)(f)
        except Exception:
            return ""
        return key_text(html_text(raw) if "<" in raw else raw)

    with ThreadPoolExecutor(max_workers=8) as pool:
        texts = list(pool.map(text_of, todo))
    items = [{"id": j["id"], "org": j["org"], "title": j["title"], "text": t}
             for j, t in zip(todo, texts) if len(t) >= 300]
    missing = sorted({j["org"] for j, t in zip(todo, texts) if len(t) < 300})
    unavailable = [j["id"] for j, t in zip(todo, texts) if len(t) < 300]

    WORK.mkdir(parents=True, exist_ok=True)
    for old in WORK.glob("*.json"):
        old.unlink()
    for n in range(0, len(items), size):
        (WORK / f"jobs_{n // size:02d}.json").write_text(
            json.dumps(items[n:n + size], ensure_ascii=False, indent=1))
    (WORK / "titles.json").write_text(json.dumps(titles, ensure_ascii=False, indent=0))
    (WORK / "unavailable.json").write_text(json.dumps(unavailable))
    print(f"wrote {len(items)} postings in {-(-len(items) // size)} files to {WORK}")
    if missing:
        print(f"no description available for some postings of: {', '.join(missing)}")


def apply():
    cache, zh = details.load(), translate.load()
    n_d = n_z = 0
    for f in sorted(WORK.glob("out_*.json")):
        for jid, d in json.loads(f.read_text()).items():
            cache[jid] = details.clean(d)
            n_d += 1
    na = WORK / "unavailable.json"
    for jid in (json.loads(na.read_text()) if na.exists() else []):
        if "summary" not in cache.get(jid, {}):  # not got now: the scheduled run tries again (jd_wait)
            cache[jid] = dict(cache.get(jid, {}), later=True)
    for f in sorted(WORK.glob("zh_*.json")):
        for title, t in json.loads(f.read_text()).items():
            if t.strip():
                zh[title] = t.strip()
                n_z += 1
    data = json.loads(DATA.read_text())
    for j in data["jobs"]:
        j["title_zh"] = zh.get(j["title"], j.get("title_zh", ""))
        details.merge(j, cache.get(j["id"], {}))
    details.CACHE.write_text(json.dumps(dict(sorted(cache.items())), ensure_ascii=False, indent=0))
    translate.CACHE.write_text(json.dumps(dict(sorted(zh.items())), ensure_ascii=False, indent=0))
    DATA.write_text(json.dumps(data, ensure_ascii=False, indent=1))
    left = sum(1 for j in data["jobs"] if not j["summary"] and not j["no_jd"])
    na_n = sum(1 for j in data["jobs"] if j["no_jd"])
    print(f"applied {n_d} summaries and {n_z} translations; {left} postings still without summary, "
          f"{na_n} without an available description")


if __name__ == "__main__":
    if sys.argv[1:2] == ["export"]:
        export(int(sys.argv[3]) if sys.argv[2:3] == ["--size"] else 60)
    elif sys.argv[1:2] == ["apply"]:
        apply()
    else:
        print(__doc__)
