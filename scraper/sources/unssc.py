"""UNSSC (UN System Staff College, Turin/Bonn) - "Work with us" table on
unssc.org/about/employment-opportunities (Drupal, server-rendered).

Each row gives code (VA_/IC_/INT_... + number), position, issue date and application deadline
(a date; the 12:00 time in the markup is Drupal's default, not a stated closing time). The
vacancy notice itself is only a PDF linked from the title; the job URL is the vacancy's
Drupal page (/node/<id>, the id from the "Apply" link), which links that PDF.
describe() extracts the PDF's text when the optional pypdf package is installed, else
returns "" (no description).
"""
import io
import re
from urllib.parse import parse_qs, urljoin, urlparse

from scraper.common import get, iso_date, job, soup, text

ORG = "UNSSC"
BASE = "https://www.unssc.org"
PAGE = BASE + "/about/employment-opportunities"
CODE_GRADE = {"IC": "Consultant", "INT": "Intern"}

_pdfs = {}  # job url -> vacancy notice PDF url


def _grade(title, code):
    m = re.search(r"\b([PDG])[-\s]?(\d)\b", title)
    if m:
        return "%s-%s" % m.groups()
    return CODE_GRADE.get(re.split(r"[_/\s]", code.upper())[0], "")


def describe(job):
    try:
        from pypdf import PdfReader  # optional dependency
    except ImportError:
        return ""
    pdf = _pdfs.get(job["url"])
    if not pdf and "/node/" in job["url"]:
        a = soup(get(job["url"]).text).select_one('a[href$=".pdf"]')
        pdf = urljoin(BASE, a["href"]) if a else ""
    if not pdf:
        return ""
    reader = PdfReader(io.BytesIO(get(pdf).content))
    return "\n".join(p.extract_text() or "" for p in reader.pages)


def _date(tr, cls):
    t = tr.select_one("td.%s time[datetime]" % cls)
    return (t["datetime"][:10] if t else "") or iso_date(text(tr.select_one("td." + cls)))


def fetch():
    page = soup(get(PAGE).text)
    table = page.select_one("td.views-field-field-vacancy-code-1")
    table = table.find_parent("table") if table else page.find("table")
    if table is None:
        if "employment" not in page.get_text(" ").lower():
            raise RuntimeError("UNSSC employment page not recognised")
        return []
    out = []
    for tr in table.select("tbody tr"):
        a = tr.select_one("td.views-field-title a[href]")
        if not a:
            continue
        code = text(tr.select_one("td.views-field-field-vacancy-code-1"))
        apply = tr.select_one("td.views-field-nid a[href]")
        nid = parse_qs(urlparse(apply["href"]).query).get("vacancy", [""])[0] if apply else ""
        pdf = urljoin(BASE, a["href"])
        url = "%s/node/%s" % (BASE, nid) if nid else pdf
        _pdfs[url] = pdf
        title = text(a)
        out.append(job(ORG, code or nid or title, title, url, grade=_grade(title, code),
                       posted=_date(tr, "views-field-field-issue-date"),
                       deadline=_date(tr, "views-field-field-application-deadline")))
    return out
