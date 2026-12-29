"""Black Sea Trade and Development Bank - Drupal page bstdb.org/career, two tables:
"Current vacancies" (Ref.No, Position, Closing Date, Status) and "Internships" (RefNo,
Department, Status). Only rows with Status "Open" are kept; closed, under-review and
filled rows stay in the table without a link. Internship rows stay "Open" all year (posted January
for a June start), so they are kept as standing calls ("Internship - <Department>", marked
standing: run.standing_deadline); the table is only on the page while the call is open.
Vacancy pages: /current-vacancies/<slug>. Location, posted date and position type are only on
those pages (left to the description step; page_describe reads them).

Closing time: the vacancy table's <time datetime="2027-01-04T15:30:00Z"> is a real UTC
instant (the posting says "Mon, 4 Jan 2027 - 17:30", Greece time), so deadline_at is that
instant in Athens time and deadline its Athens date. Drupal date-only values (T00:00 / T12:00 UTC) get no
time.
"""
import re
from datetime import datetime
from zoneinfo import ZoneInfo

from bs4 import BeautifulSoup

from scraper.common import get, instant, iso_date, job, local_date

ORG = "BSTDB"
BASE = "https://www.bstdb.org"
PAGE = BASE + "/career"
TZ = "Europe/Athens"


def _cells(table, tr):
    heads = [th.get_text(" ", strip=True).lower().rstrip(".:") for th in table.select("thead th")]
    return dict(zip(heads, tr.find_all("td")))


def _internships(table, seen):
    out = []
    for tr in table.select("tbody tr"):
        c = _cells(table, tr)
        status = c.get("status")
        if status is None or status.get_text(" ", strip=True).lower() != "open":
            continue
        dept = c.get("department")
        dept = dept.get_text(" ", strip=True) if dept is not None else ""
        ref = c.get("refno") or c.get("ref.no") or c.get("ref no")
        ref = ref.get_text(" ", strip=True) if ref is not None else ""
        jid = "intern-" + (ref or re.sub(r"\W+", "-", dept.lower()).strip("-"))
        if not dept or jid in seen:
            continue
        seen.add(jid)
        a = tr.find("a", href=True)
        url = (a["href"] if a["href"].startswith("http") else BASE + a["href"]) if a else PAGE
        j = job(ORG, jid, "Internship - " + dept, url, grade="Intern", unit=dept, location="Thessaloniki, Greece")
        j["standing"] = True
        out.append(j)
    return out


def fetch():
    s = BeautifulSoup(get(PAGE).text, "lxml")
    out, seen = [], set()
    for table in s.find_all("table"):
        heads = " ".join(th.get_text(" ", strip=True).lower() for th in table.select("thead th"))
        if "status" not in heads:
            continue
        if "closing" not in heads:  # the internship table (see above)
            out += _internships(table, seen)
            continue
        for tr in table.select("tbody tr"):
            c = _cells(table, tr)
            status = c.get("status")
            a = tr.find("a", href=True)
            if a is None or status is None or status.get_text(" ", strip=True).lower() != "open":
                continue
            ref = (c.get("ref.no") or c.get("refno") or c.get("ref no"))
            ref = ref.get_text(" ", strip=True) if ref is not None else ""
            jid = ref or a["href"].rstrip("/").split("/")[-1]
            if jid in seen:
                continue
            seen.add(jid)
            deadline = deadline_at = ""
            closing = c.get("closing date")
            t = closing.find("time", datetime=True) if closing is not None else None
            if t is not None:
                at = instant(t["datetime"])
                if at and not re.search(r"T(00|12):00:00", t["datetime"]):
                    deadline_at = datetime.fromisoformat(at).astimezone(ZoneInfo(TZ)).isoformat()
                    deadline = local_date(at, TZ)
                else:
                    deadline = iso_date(t["datetime"])
            elif closing is not None:
                deadline = iso_date(closing.get_text(" ", strip=True))
            url = a["href"] if a["href"].startswith("http") else BASE + a["href"]
            out.append(job(ORG, jid, a.get_text(" ", strip=True), url,
                           deadline=deadline,
                           deadline_at=deadline_at))
    return out
