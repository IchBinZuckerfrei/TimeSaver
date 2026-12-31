"""PIE Network (Partners in Education) member job board - pie-network.org/meet-our-members/network-job-board/.

Server-rendered WordPress list (a.pie-job-wrapper: h4 title, .job-org employer, "Location:" and
"Application Deadline: Month D, YYYY"); only postings whose deadline has not passed are listed
(a handful). Each links to the employer's own page, a search firm's page, a PDF or a Google Drive
file, so describe() returns text only for HTML pages. No robots.txt."""
from scraper.boards import roles
from scraper.common import get, html_text, iso_date, job, soup, text
import re

ORG = "PIE Network"
PAGE = "https://www.pie-network.org/meet-our-members/network-job-board/"


def fetch():
    page = get(PAGE).text
    s = soup(page)
    if not s.select_one(".pie-job-board-wrapper"):
        raise RuntimeError("pie-network.org: job board markup not found (layout changed?)")
    out = []
    for a in s.select("a.pie-job-wrapper"):
        d = text(a.select_one(".details"))
        loc = re.search(r"Location:\s*(.*?)\s*(?:Application Deadline:|$)", d)
        dl = re.search(r"Deadline:\s*(.+)$", d)
        out.append(job(ORG, a.get("id", a["href"]), text(a.select_one("h4")), a["href"],
                       location=loc.group(1) if loc else "",
                       deadline=iso_date(dl.group(1)) if dl else "",
                       unit=text(a.select_one(".job-org"))))
    return roles(ORG, out)


def describe(j):
    url = j["url"]
    if "drive.google.com" in url or url.lower().endswith(".pdf"):
        return ""
    r = get(url)
    return html_text(r.text) if "html" in r.headers.get("content-type", "") else ""
