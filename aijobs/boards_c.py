"""ATS adapters written for agent C's organizations (Private Sector tab).

bamboohr(org, company): BambooHR's public careers JSON, <company>.bamboohr.com/careers/list (the
same data the embed script jobs2.php / embed2.php renders) and /careers/<id>/detail for the text.

jazzhr(org, company): JazzHR (Resumator) board <company>.applytojob.com/apply, server-rendered
li.list-group-item rows (title link, map-marker location); the posting page carries the
description (use scraper.common.page_describe).
The list carries no description or dates, so describe_bamboohr() fetches the detail JSON; modules
use it as their `describe`. Locations come from atsLocation (city, state, country); remote is
added when the posting says so."""
from scraper.common import get, html_text, job, session, soup, text

TIMEOUT = 30


def _location(j):
    a = j.get("atsLocation") or {}
    parts = [a.get("city"), a.get("state") or a.get("province"), a.get("country")]
    loc = ", ".join(p for p in parts if p)
    if j.get("isRemote"):
        loc = ("Remote; " + loc) if loc else "Remote"
    return loc


def bamboohr(org, company):
    r = session.get("https://%s.bamboohr.com/careers/list" % company, timeout=TIMEOUT,
                    headers={"Accept": "application/json"})
    r.raise_for_status()
    data = r.json()
    if "result" not in data:
        raise RuntimeError("BambooHR %s: unexpected response" % company)
    return [job(org, j["id"], j.get("jobOpeningName", ""),
                "https://%s.bamboohr.com/careers/%s" % (company, j["id"]),
                location=_location(j), unit=j.get("departmentLabel") or "",
                grade=j.get("employmentStatusLabel") or "")
            for j in data["result"]]


def describe_bamboohr(j):
    """Posting text from /careers/<id>/detail (the posting page itself is a JS app)."""
    base, _, pid = j["url"].rpartition("/careers/")
    r = get("%s/careers/%s/detail" % (base, pid), headers={"Accept": "application/json"})
    opening = r.json()["result"]["jobOpening"]
    return html_text(opening.get("description") or "")


def jazzhr(org, company):
    r = get("https://%s.applytojob.com/apply" % company)
    s = soup(r.text)
    rows = s.select("li.list-group-item")
    if not rows and "list-group" not in r.text and "no open" not in r.text.lower():
        raise RuntimeError("JazzHR %s: board markup not found (layout changed?)" % company)
    out = []
    for li in rows:
        a = li.select_one("h3 a[href]")
        if not a:
            continue
        locs = [text(x) for x in li.select("ul li")]
        out.append(job(org, a["href"].rstrip("/").split("/")[-2], text(a), a["href"],
                       location="; ".join(l for l in locs if l)))
    return out
