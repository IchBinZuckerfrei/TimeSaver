"""Adapters for hosted job-board APIs that small research organizations use
(Lever, Greenhouse, Ashby; Workable is common.workable), plus a shared filter for
postings that are not actual roles.

Each adapter returns every published posting in one request, with the full description,
so modules need no describe(). None of these boards exposes a closing date, except
Greenhouse's optional application_deadline (a timestamp with offset).
"""
import html
import re
from datetime import datetime, timezone
from zoneinfo import ZoneInfo

from scraper.common import TIMEOUT, instant, iso_date, job, local_date, session

# expressions of interest, talent pools and general applications are not vacancies
NOT_A_ROLE = re.compile(r"(?i)\b(expressions?\s+of\s+interest|EOI|talent\s+pool|"
                        r"general\s+application|open\s+application|talent\s+community|"
                        # 2026-12-31: Amazon's "test-do-not-apply …", Goodfire's "General Interest",
                        # Harmonic's "General Opportunity", Wing's "Open Career Opportunities"
                        r"do[\s-]+not[\s-]+apply|general\s+interest|general\s+opportunit(y|ies)|"
                        r"open\s+career\s+opportunit(y|ies))\b")
DROPPED = {}  # org -> postings dropped by roles() in the last fetch (for test reports)


def roles(org: str, jobs: list) -> list:
    """jobs without expressions of interest / talent pools / general applications."""
    keep = [j for j in jobs if not NOT_A_ROLE.search(j["title"])]
    DROPPED[org] = len(jobs) - len(keep)
    return keep


def standing(jobs: list, rx=NOT_A_ROLE) -> list:
    """国际组织 tab: standing calls (EOIs, talent pools, ...) stay, marked "standing"; the user's rule
    of 2026-12-27: run.standing_deadline closes them two months after posting."""
    for j in jobs:
        if rx.search(j["title"]):
            j["standing"] = True
    return jobs


def _ms_date(ms) -> str:
    """Epoch milliseconds -> 'YYYY-MM-DD' (UTC)."""
    try:
        return datetime.fromtimestamp(int(ms) / 1000, tz=timezone.utc).strftime("%Y-%m-%d")
    except (TypeError, ValueError, OverflowError):
        return ""


def lever(org: str, slug: str, host: str = "api.lever.co") -> list:
    """Lever public postings API (jobs.lever.co/<slug>; EU accounts use api.eu.lever.co).
    The description is the posting's intro, its lists (responsibilities, requirements, ...)
    and closing text, as HTML."""
    r = session.get("https://%s/v0/postings/%s" % (host, slug), params={"mode": "json"},
                    timeout=TIMEOUT)
    r.raise_for_status()
    out = []
    for p in r.json():
        cat = p.get("categories") or {}
        locs = cat.get("allLocations") or ([cat["location"]] if cat.get("location") else [])
        loc = "; ".join(locs)
        if p.get("workplaceType") == "remote" and "remote" not in loc.lower():
            loc = (loc + " (remote)").strip()
        parts = [p.get("description") or ""]
        for l in p.get("lists") or []:
            parts.append("<h3>%s</h3><ul>%s</ul>" % (l.get("text") or "", l.get("content") or ""))
        parts.append(p.get("additional") or "")
        unit = " · ".join(x for x in (cat.get("department"), cat.get("team")) if x)
        out.append(job(org, p["id"], p.get("text", ""),
                       p.get("hostedUrl") or "https://jobs.lever.co/%s/%s" % (slug, p["id"]),
                       location=loc, grade=cat.get("commitment") or "", unit=unit,
                       posted=_ms_date(p.get("createdAt")),
                       description="\n".join(x for x in parts if x)))
    return out


def greenhouse(org: str, token: str, tz: str = "") -> list:
    """Greenhouse public job board API (boards-api.greenhouse.io serves EU-hosted boards too).
    content=true adds the description (HTML-escaped in the JSON) and departments.
    application_deadline, when set, is an instant; deadline is its date in `tz` if given."""
    r = session.get("https://boards-api.greenhouse.io/v1/boards/%s/jobs" % token,
                    params={"content": "true"}, timeout=TIMEOUT)
    r.raise_for_status()
    out = []
    for j in r.json().get("jobs", []):
        meta = {m.get("name"): m.get("value") for m in (j.get("metadata") or [])}
        kind = meta.get("Employment Type") or ""
        raw = j.get("application_deadline") or ""
        at = instant(raw)
        if at and tz:
            at = datetime.fromisoformat(at).astimezone(ZoneInfo(tz)).isoformat(timespec="seconds")
        out.append(job(org, str(j["id"]), j.get("title", ""), j.get("absolute_url", ""),
                       location=(j.get("location") or {}).get("name", ""),
                       grade=kind if isinstance(kind, str) else "",
                       unit=", ".join(d.get("name", "") for d in (j.get("departments") or [])),
                       posted=iso_date(j.get("first_published") or j.get("updated_at") or ""),
                       deadline=(local_date(at, tz) if at and tz else "") or iso_date(raw),
                       deadline_at=at,
                       description=html.unescape(j.get("content") or "")))
    return out


ASHBY_TYPES = {"FullTime": "Full-time", "PartTime": "Part-time", "Intern": "Intern",
               "Contract": "Contract", "Temporary": "Temporary"}


def ashby(org: str, board: str) -> list:
    """Ashby public job board API (jobs.ashbyhq.com/<board>); unlisted postings are skipped."""
    r = session.get("https://api.ashbyhq.com/posting-api/job-board/" + board, timeout=TIMEOUT)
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
        out.append(job(org, j["id"], j.get("title", ""),
                       j.get("jobUrl") or "https://jobs.ashbyhq.com/%s/%s" % (board, j["id"]),
                       location=loc, grade=ASHBY_TYPES.get(kind, kind), unit=unit,
                       posted=iso_date(j.get("publishedAt") or ""),
                       description=j.get("descriptionHtml") or j.get("descriptionPlain") or ""))
    return out
