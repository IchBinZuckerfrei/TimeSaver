"""UNFCCC - 'Current openings' page. unfccc.int sits behind an Incapsula bot wall that
blocks scripted requests, so the page is read through the r.jina.ai reader proxy
(optional JINA_API_KEY env var raises its rate limit) and parsed from Markdown.
The 'Application period' column has dates only and the page states no closing time,
so deadline_at is left blank. When the reader is refused too, fetch() reads UNjobnet's repost of the
openings instead (scraper/unjobnet.py, the user's wish of 2026-12-28; ids "UNFCCC:unj…", links to UNjobnet,
closing instants as UNjobnet gives them)."""
import os
import re
from datetime import date

from scraper import unjobnet
from scraper.common import session, job, TIMEOUT

ORG = "UNFCCC"
PAGE = "https://unfccc.int/secretariat/employment/recruitment"
MONTHS = {m: i for i, m in enumerate(
    "Jan Feb Mar Apr May Jun Jul Aug Sep Oct Nov Dec".split(), 1)}


def _date(s, year_hint):
    m = re.match(r"\s*(\d{1,2})\s+([A-Za-z]{3})[a-z]*\s*(\d{4})?", s)
    if not m or m.group(2).title() not in MONTHS:
        return ""
    y = int(m.group(3)) if m.group(3) else year_hint
    try:
        return date(y, MONTHS[m.group(2).title()], int(m.group(1))).isoformat()
    except ValueError:
        return ""


def fetch():
    try:
        return _openings_page()
    except Exception as err:  # unfccc.int's Incapsula wall: UNjobnet's repost instead
        print(f"UNFCCC: openings page unavailable ({type(err).__name__}: {err}); reading UNjobnet")
        return unjobnet.fetch(ORG, "UNFCCC", "Europe/Berlin")


def _openings_page():
    headers = {"Accept": "text/plain", "X-Return-Format": "markdown"}
    if os.environ.get("JINA_API_KEY"):
        headers["Authorization"] = "Bearer " + os.environ["JINA_API_KEY"]
    r = session.get("https://r.jina.ai/" + PAGE, headers=headers, timeout=90)
    r.raise_for_status()
    md = r.text
    start = md.find("### ")
    end = md.find("# Status of selection process")
    if start < 0 or end < 0:
        raise RuntimeError("UNFCCC openings section not found")
    today = date.today()
    out, category = [], ""
    for line in md[start:end].splitlines():
        if line.startswith("### "):
            category = line[4:].strip()
            continue
        cells = [c.strip() for c in line.strip().strip("|").split("|")]
        if len(cells) < 5 or "»" not in cells[0]:
            continue
        m = re.match(r"\[(.+?)»?\]\((\S+)\)", cells[0])
        title, url = (m.group(1), m.group(2)) if m else (cells[0], PAGE)
        unit = re.sub(r"\[(.*?)\]\(.*?\)", r"\1", cells[2])
        period = cells[3].split(" - ")
        ref = cells[4]
        posted = _date(period[0], today.year)
        if posted and posted > today.isoformat():
            posted = _date(period[0], today.year - 1)
        deadline = _date(period[-1], today.year) if len(period) > 1 else ""
        if deadline and posted and deadline < posted:
            deadline = _date(period[-1], today.year + 1)
        grade = cells[1] if cells[1] not in ("N/A", "") else ""
        out.append(job(ORG, ref or title, title.rstrip("»"), url,
                       location="Bonn, Germany", grade=" · ".join(x for x in (grade, category) if x),
                       unit=unit, posted=posted, deadline=deadline))
    return out
