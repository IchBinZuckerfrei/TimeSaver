"""New Development Bank (Shanghai) - SAP SuccessFactors career site career15.sapsf.cn,
company "newdevelop" (ndb.int/careers links there; "newdevelopD" is an old test instance, not read).

The career pages render their list in the browser; SuccessFactors' public XML feed of the same
list (career?company=...&career_ns=job_listing_summary&resultType=XML) gives each job's ReqId,
title and full description, so it is the list. The feed is not well-formed enough for an XML
parser, so <Job> blocks are cut out with regexes. The description's header states the
department, "Closing on: 31 December, 2026 at 11:59pm (China Standard Time)" (sometimes without
the year: the next such day), "Duty Station" and "Contract Type".
"""
import re
from datetime import date, datetime

from scraper.common import duration_zh, get, html_text, job, local_instant

ORG = "NDB"
BASE = "https://career15.sapsf.cn"
COMPANY = "newdevelop"
FEED = BASE + "/career?company=%s&career_ns=job_listing_summary&resultType=XML" % COMPANY
URL = BASE + "/career?career_ns=job_listing&company=%s&navBarLevel=JOB_SEARCH&career_job_req_id=%%s" % COMPANY
TZ = "Asia/Shanghai"  # China Standard Time, as the postings state
FIELD_END = r"(?=\s+(?:Department/Division|Closing on|Reports To|Direct Reports|Duty Station|Contract Type|" \
            r"Target Market|Relocation|Job Description|Job Title)\s*:|\s+About NDB|\s+The New Development Bank|$)"


def _field(t, label):
    m = re.search(label + r"\s*:\s*(.+?)" + FIELD_END, t)
    return m.group(1).strip(" ,;") if m else ""


def _closing(t, today=None):
    """('YYYY-MM-DD', 'HH:MM') from 'Closing on: 31 December, 2026 at 11:59pm (China Standard Time)'."""
    m = re.search(r"Closing on\s*:?\s*(.+?)\s+at\s+(\d{1,2})[:.](\d{2})\s*([ap]\.?m)", t, re.I)
    if not m:
        return "", ""
    raw = " ".join(m.group(1).replace(",", " ").split())
    hh = int(m.group(2)) % 12 + (12 if m.group(4)[0].lower() == "p" else 0)
    hhmm = "%02d:%s" % (hh, m.group(3))
    for fmt in ("%d %B %Y", "%B %d %Y", "%d %b %Y", "%b %d %Y"):
        try:
            return datetime.strptime(raw, fmt).strftime("%Y-%m-%d"), hhmm
        except ValueError:
            pass
    today = today or date.today()
    for fmt in ("%B %d", "%d %B"):  # no year: the next such day
        try:
            d = datetime.strptime(raw, fmt).date().replace(year=today.year)
        except ValueError:
            continue
        if d < today:
            d = d.replace(year=today.year + 1)
        return d.isoformat(), hhmm
    return "", ""


def fetch():
    r = get(FEED)
    blocks = re.findall(rb"<Job>.*?</Job>", r.content, re.S)
    if not blocks and b"<Job-Listing" not in r.content:
        raise RuntimeError("NDB job feed not found")
    out = []
    for b in blocks:
        rid = re.search(rb"<ReqId>\s*(\d+)\s*</ReqId>", b)
        title = re.search(rb"<JobTitle><!\[CDATA\[(.*?)\]\]></JobTitle>", b, re.S)
        desc = re.search(rb"<Job-Description><!\[CDATA\[(.*?)\]\]></Job-Description>", b, re.S)
        if not rid or not title:
            continue
        html = desc.group(1).decode("utf-8", "replace") if desc else ""
        t = " ".join(html_text(html).split())
        day, hhmm = _closing(t)
        out.append(job(ORG, rid.group(1).decode(), " ".join(title.group(1).decode().split()),
                       URL % rid.group(1).decode(),
                       location=_field(t, "Duty Station"),
                       unit=_field(t, "Department/Division"),
                       deadline=day, deadline_at=local_instant(day, hhmm, TZ) if day else "",
                       duration=duration_zh(re.sub(r"(?i)^.*?(\d+\s*(years?|months?)).*$", r"\1",
                                                   _field(t, "Contract Type"))),
                       description=html))
    return out
