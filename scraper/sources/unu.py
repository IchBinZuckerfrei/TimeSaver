"""United Nations University -- careers.unu.edu (Recruitee ATS, public offers API)."""
import re
from datetime import datetime, timedelta

from scraper.common import TIMEOUT, job, session

ORG = "UNU"
API = "https://careers.unu.edu/api/offers/"

GRADE_RE = re.compile(r"\b(P|D|G|NO|GS)-?\s?(\d)\b|\b(PSA|Roster|Consultant|Intern(?:ship)?)\b", re.I)


def _date(ts, shift_hours=0):
    """Recruitee timestamps are UTC ('2027-01-10 18:59:59 UTC'). Deadlines are
    23:59 local time at the duty station, so shift back a few hours to land on
    the local calendar day for most time zones."""
    if not ts:
        return ""
    try:
        dt = datetime.strptime(ts[:19], "%Y-%m-%d %H:%M:%S")
    except ValueError:
        return ts[:10]
    return (dt - timedelta(hours=shift_hours)).strftime("%Y-%m-%d")


def _grade(title, tags):
    m = GRADE_RE.search(title)
    if m:
        if m.group(1):
            return f"{m.group(1).upper()}-{m.group(2)}"
        g = m.group(3)
        return "Intern" if g.lower().startswith("intern") else (g.upper() if g.lower() == "psa" else g.title())
    for t in tags or []:
        if t.lower() in ("consultant", "intern", "internship", "fellowship"):
            return t.title()
    return ""


def fetch():
    r = session.get(API, timeout=TIMEOUT)
    r.raise_for_status()
    out = []
    for o in r.json().get("offers", []):
        if o.get("status", "published") != "published":
            continue
        locs = [l.get("name") or l.get("city") or "" for l in (o.get("locations") or [])]
        location = o.get("location") or ", ".join(x for x in locs if x)
        if o.get("remote") and "remote" not in location.lower():
            location = (location + " / Remote").strip(" /")
        out.append(job(
            ORG, str(o["id"]), o.get("title", ""),
            o.get("careers_url") or f"https://careers.unu.edu/o/{o.get('slug', '')}",
            location=location, grade=_grade(o.get("title", ""), o.get("tags")),
            unit=o.get("department") or "",
            posted=_date(o.get("published_at")),
            deadline=_date(o.get("close_at"), shift_hours=6)))
    return out
