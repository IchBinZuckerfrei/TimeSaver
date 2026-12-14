"""UNICEF vacancies from the sitemap of its careers site.

jobs.unicef.org (search pages, job pages, RSS) answers plain requests with an
AWS WAF JavaScript challenge (HTTP 202, empty body), which we do not try to get
around. robots.txt points crawlers to https://jobs.unicef.org/sitemap.xml, which
is served normally and lists one URL per open posting:
    https://jobs.unicef.org/jobs/wash-specialist-p-3-ft-00072962-lilongwe-malawi-esar-malawi
Title and grade are therefore reconstructed from the URL slug (lower-case, no
punctuation); location, unit and dates are not available from this channel.
"""
import re

from bs4 import BeautifulSoup

from scraper.common import TIMEOUT, job, session

ORG = "UNICEF"
SITEMAP = "https://jobs.unicef.org/sitemap.xml"

_GRADE_PATTERNS = [
    (r"\b(p|d)[ -]?([1-7])\b", lambda m: "%s-%s" % (m.group(1).upper(), m.group(2))),
    (r"\bno[ -]?([1-4abcd])\b", lambda m: "NO-%s" % m.group(1).upper()),
    (r"\bg[ -]?([1-7])\b", lambda m: "G-%s" % m.group(1)),
    (r"\bgs[ -]?([1-7])\b", lambda m: "G-%s" % m.group(1)),
    (r"\b(consultant|consultancy|consultoria|consultor|consultance)\b", lambda m: "Consultant"),
    (r"\b(intern|internship|stage|pasantia)\b", lambda m: "Intern"),
]

_UPPER = {"wash", "unicef", "ft", "ta", "hiv", "aids", "gbv", "sbc", "ict", "hr",
          "esar", "wcar", "lacr", "mena", "eapr", "rosa", "ecaro", "apr", "o/p", "op",
          "un", "ngo", "pseah", "ecd", "rmi", "sop", "dpc", "gpd", "f2f", "aap"}


def _grade(words):
    text = " ".join(words)
    for pat, fmt in _GRADE_PATTERNS:
        m = re.search(pat, text)
        if m:
            return fmt(m)
    return ""


def _title(slug):
    words = slug.split("-")
    # re-join grade tokens split by slugging: "p 3" -> "P-3", "no 2" -> "NO-2"
    text = " ".join(w.upper() if w in _UPPER else w for w in words)
    text = re.sub(r"\b(p|d|g|no) ([1-7abcd])\b", lambda m: "%s-%s" % (m.group(1).upper(), m.group(2).upper()), text)
    return text[:1].upper() + text[1:]


def fetch():
    r = session.get(SITEMAP, timeout=TIMEOUT)
    r.raise_for_status()
    if not r.content.strip():
        raise RuntimeError("empty sitemap (HTTP %s, WAF action %s)"
                           % (r.status_code, r.headers.get("x-amzn-waf-action")))
    soup = BeautifulSoup(r.content, "xml")
    out, seen = [], set()
    for loc in soup.find_all("loc"):
        url = loc.get_text(strip=True)
        m = re.search(r"/jobs/([^/?#]+)/?$", url)
        if not m:
            continue
        slug = m.group(1)
        if slug in seen:
            continue
        seen.add(slug)
        words = slug.split("-")
        out.append(job(ORG, slug, _title(slug), url, grade=_grade(words)))
    if not out:
        raise RuntimeError("sitemap had no /jobs/ URLs")
    return out
