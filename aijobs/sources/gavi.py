"""Gavi, the Vaccine Alliance - fRecruit (Salesforce Sites) job list.

gavi.org/about-us/work-us/vacancies links to the public fRecruit portal
(fs-2662.my.salesforce-sites.com/recruit/fRecruit__ApplyJobList?portal=Global), a
server-rendered table: Vacancy No, Job Title, Location, Close Date. Each posting page
(fRecruit__ApplyJob?vacancyNo=...) is a label/value table with Team, Career Step Level
(Gavi's grade) and the full Job Description, so it is fetched too (a handful of postings).
The list states "the deadline for submission is midnight Geneva, Switzerland time-zone on the
closing date", so deadline_at is 23:59 Geneva time on the Close Date.
The standing "Spontaneous application? Please register your CV" entry (VN2550) is not a vacancy and
is skipped. Moved here from the 国际组织 tab at the user's request (2026-12-31).
"""
import re

from scraper.boards import roles
from scraper.common import get, iso_date, job, local_instant, pmap, soup, text

ORG = "Gavi"
BASE = "https://fs-2662.my.salesforce-sites.com"
LIST = BASE + "/recruit/fRecruit__ApplyJobList"
SKIP = re.compile(r"(?i)spontaneous|register your cv|expressions? of interest")
TZ = "Europe/Zurich"


def _detail(vacancy_no):
    """Label -> value text from the posting page, plus the description HTML."""
    try:
        s = soup(get(BASE + "/recruit/fRecruit__ApplyJob",
                     params={"vacancyNo": vacancy_no, "portal": "Global"}).text)
    except Exception:
        return {}  # details are optional
    out = {}
    for th in s.select("th.labelCol"):
        td = th.find_next_sibling("td")
        label = text(th)
        if not td or not label:
            continue
        if label == "Job Description":
            rich = td.select_one(".sfdc_richtext") or td
            out["description"] = rich.decode_contents()
        else:
            out[label] = text(td)
    return out


def fetch():
    s = soup(get(LIST, params={"portal": "Global"}).text)
    rows = []
    for tr in s.select("tr"):
        a = tr.select_one("a[href*='fRecruit__ApplyJob?vacancyNo=']")
        cells = [text(td) for td in tr.find_all("td")]
        if not a or len(cells) < 4:
            continue
        m = re.search(r"vacancyNo=([^&]+)", a["href"])
        no = m.group(1) if m else cells[0]
        rows.append((no, cells))

    out = []
    for (no, cells), d in zip(rows, pmap(lambda r: _detail(r[0]), rows, workers=4)):
        deadline = iso_date(cells[3] or d.get("Close Date", ""))
        step = d.get("Career Step Level", "")
        out.append(job(ORG, no, cells[1] or d.get("Job Title", ""),
                       BASE + "/recruit/fRecruit__ApplyJob?vacancyNo=%s&portal=Global" % no,
                       location=cells[2] or d.get("Location", ""),
                       grade=("Career Step " + step) if step else "",
                       unit=d.get("Team", ""),
                       deadline=deadline,
                       deadline_at=local_instant(deadline, "23:59", TZ),
                       description=d.get("description", "")))
    return roles(ORG, [j for j in out if j["id"] != ORG + ":VN2550" and not SKIP.search(j["title"])])
