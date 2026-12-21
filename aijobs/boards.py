"""Ashby with pay ranges. scraper/boards.ashby() doesn't request compensation and
scraper.common.job() has no pay field, so OpenAI's board is read here; the rest of the posting
is built the same way."""
from scraper.boards import ASHBY_TYPES
from scraper.common import TIMEOUT, iso_date, job, session


def _pay(c: dict) -> str:
    """'$255K – $405K' from Ashby's compensation summary (equity and other components dropped)."""
    s = c.get("scrapeableCompensationSalarySummary") or c.get("compensationTierSummary") or ""
    return s.split(" • ")[0].strip()


def ashby(org: str, board: str) -> list:
    """Ashby public job board API (jobs.ashbyhq.com/<board>) with compensation; unlisted postings
    are skipped. Each job also gets "salary"."""
    r = session.get("https://api.ashbyhq.com/posting-api/job-board/" + board,
                    params={"includeCompensation": "true"}, timeout=TIMEOUT)
    r.raise_for_status()
    out = []
    for j in r.json().get("jobs", []):
        if j.get("isListed") is False:
            continue
        locs = [j.get("location") or ""] + [(l or {}).get("location") or ""
                                            for l in (j.get("secondaryLocations") or [])]
        loc = "; ".join(dict.fromkeys(x for x in locs if x))
        if j.get("isRemote") and "remote" not in loc.lower():
            loc = (loc + " (remote)").strip()
        kind = j.get("employmentType") or ""
        unit = " · ".join(dict.fromkeys(x for x in (j.get("department"), j.get("team")) if x))
        d = job(org, j["id"], j.get("title", ""),
                j.get("jobUrl") or "https://jobs.ashbyhq.com/%s/%s" % (board, j["id"]),
                location=loc, grade=ASHBY_TYPES.get(kind, kind), unit=unit,
                posted=iso_date(j.get("publishedAt") or ""),
                description=j.get("descriptionHtml") or j.get("descriptionPlain") or "")
        d["salary"] = _pay(j.get("compensation") or {})
        out.append(d)
    return out
