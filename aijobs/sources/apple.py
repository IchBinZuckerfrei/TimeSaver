"""Apple - jobs.apple.com search pages, team "Machine Learning and AI" (MLAI, ~300 roles).

The pages are server-rendered; window.__staticRouterHydrationData holds 20 results a page. Apple's
other ~2,600 openings are mostly retail, hardware and operations, and the site's free-text search
is not applied server-side, so only this team is read. describe() reads the same hydration JSON
on the details page (summary, description, responsibilities, qualifications, pay footer)."""
import json
import re

from scraper.common import get, html_text, iso_date, job

ORG = "Apple"
BASE = "https://jobs.apple.com/en-us/"
TEAM = "machine-learning-and-ai-SFTWR-MCHLN"
PER_PAGE = 20
DATA = re.compile(r'__staticRouterHydrationData = JSON\.parse\((".*?")\);', re.S)


def _data(url: str, **params) -> dict:
    m = DATA.search(get(url, params=params).text)
    if not m:
        raise RuntimeError("no hydration data at " + url)
    return json.loads(json.loads(m.group(1)))["loaderData"]


def fetch():
    out, seen, page, total = [], set(), 1, None
    while total is None or len(seen) < total:
        d = _data(BASE + "search", team=TEAM, page=page)["search"]
        total = d.get("totalRecords") or 0
        rows = d.get("searchResults") or []
        if not rows:
            break
        for p in rows:
            pid = p.get("positionId") or p["id"]
            if pid in seen:
                continue
            seen.add(pid)
            team = p.get("team") or {}
            out.append(job(ORG, pid, p.get("postingTitle", ""),
                           "%sdetails/%s/%s?team=%s" % (BASE, pid, p.get("transformedPostingTitle", "job"),
                                                       team.get("teamCode", "")),
                           location="; ".join(l.get("name", "") for l in p.get("locations") or []),
                           unit=team.get("teamName", ""),
                           posted=iso_date(p.get("postDateInGMT") or p.get("postingDate") or "")))
        page += 1
    return out


def describe(j: dict) -> str:
    d = _data(j["url"].split("?")[0])["jobDetails"]["jobsData"]
    parts = [d.get(k) or "" for k in ("jobSummary", "description", "responsibilities",
                                       "minimumQualifications", "preferredQualifications")]
    for f in d.get("postingFooters") or []:  # pay range and benefits, per location
        for items in (f.get("localizations") or {}).values():
            for it in items or []:
                parts.append(html_text(it.get("content") or ""))
    return "\n\n".join(p for p in parts if p)
