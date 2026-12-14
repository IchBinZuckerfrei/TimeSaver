"""United Nations University -- careers.unu.edu (Recruitee ATS, public offers API).

close_at is the exact closing instant in UTC ('2027-01-10 18:59:59 UTC'); postings say
"Submissions must be received by 23:59 [duty-station time] on the deadline", so the
local calendar date is the one on which close_at falls at 23:59:59 local time."""
import re
from datetime import datetime, timedelta, timezone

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


def _closing(ts):
    """'2027-01-10 18:59:59 UTC' -> (ISO instant with offset, local deadline date)."""
    try:
        dt = datetime.strptime((ts or "")[:19], "%Y-%m-%d %H:%M:%S").replace(tzinfo=timezone.utc)
    except ValueError:
        return "", _date(ts, shift_hours=6)
    at = dt.isoformat(timespec="seconds")
    # the UTC offset (-12h..+14h, quarter hours) at which close_at reads 23:59:59 locally
    to_end = (timedelta(hours=23, minutes=59, seconds=59)
              - timedelta(hours=dt.hour, minutes=dt.minute, seconds=dt.second))
    offs = [to_end + timedelta(days=d) for d in (-1, 0, 1)]
    offs = [o for o in offs if timedelta(hours=-12) <= o <= timedelta(hours=14)
            and o % timedelta(minutes=15) == timedelta(0)]
    if len(offs) == 1:  # unambiguous (UTC close times around 10:00 could be +/-12h)
        return at, (dt + offs[0]).strftime("%Y-%m-%d")
    return at, _date(ts, shift_hours=6)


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
        deadline_at, deadline = _closing(o.get("close_at"))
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
            deadline=deadline, deadline_at=deadline_at))
    return out
