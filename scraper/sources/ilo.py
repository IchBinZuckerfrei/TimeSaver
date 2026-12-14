"""ILO - SAP SuccessFactors career site (jobs.ilo.org), "Unify" search UI.

The page loads results from POST /services/recruiting/v1/jobs (JSON), which needs
the session cookie + CSRF token embedded in the search page.
Fields: id = requisition id, filter4 = grade, filter6 = job type, filter3 = contract type,
unifiedStandardStart / End = posting start / end (dd/mm/yyyy, en_GB).
"""
import re
from datetime import datetime

from scraper.common import TIMEOUT, job, session

ORG = "ILO"
BASE = "https://jobs.ilo.org"
LOCALE = "en_GB"
# Each posting lives in one or more locales; a search only returns jobs posted in its
# locale, so French- and Spanish-only vacancies need their own sweep.
LOCALES = ("en_GB", "fr_FR", "es_ES")


def _date(text):
    try:
        return datetime.strptime((text or "").strip(), "%d/%m/%Y").strftime("%Y-%m-%d")
    except ValueError:
        return ""


def _first(v):
    if isinstance(v, list):
        return ", ".join(str(x).strip() for x in v if x)
    return str(v or "").strip()


def fetch():
    page = session.get(BASE + "/search/", params={"q": "", "locale": LOCALE}, timeout=TIMEOUT)
    page.raise_for_status()
    m = re.search(r'CSRFToken\s*=\s*"([^"]+)"', page.text)
    headers = {"Content-Type": "application/json"}
    if m:
        headers["X-CSRF-Token"] = m.group(1)

    out, seen = [], set()
    # The default (relevance) order is unstable across pages, so page through a
    # date-sorted list, then sweep a second sort order to fill any gaps from ties.
    for locale in LOCALES:
        found = set()
        for sort_by in ("date", "referencedate"):
            total = _sweep(locale, sort_by, headers, out, seen, found)
            if len(found) >= total:
                break
    return out


def _sweep(locale, sort_by, headers, out, seen, found):
    """Page through one locale + sort order; appends unseen jobs to out, returns totalJobs."""
    pageno, total = 0, None
    while pageno < 300:
        r = session.post(BASE + "/services/recruiting/v1/jobs", headers=headers, timeout=TIMEOUT, json={
            "locale": locale, "pageNumber": pageno, "sortBy": sort_by, "keywords": "",
            "location": "", "facetFilters": {}, "brand": "", "skills": [],
            "categoryId": 0, "alertId": "", "rcmCandidateId": ""})
        r.raise_for_status()
        data = r.json()
        if total is None:
            total = int(data.get("totalJobs") or 0)
        results = data.get("jobSearchResult") or []
        if not results:
            break
        for item in results:
            p = item.get("response") or {}
            jid = str(p.get("id", ""))
            found.add(jid)
            if not jid or jid in seen:
                continue
            seen.add(jid)
            url_title = p.get("unifiedUrlTitle") or p.get("urlTitle") or "job"
            loc = _first(p.get("jobLocationShort"))
            out.append(job(ORG, jid, p.get("unifiedStandardTitle") or "",
                           f"{BASE}/job/{url_title}/{jid}-{locale}/",
                           location=loc.rstrip(", "),
                           grade=_first(p.get("filter4")),
                           posted=_date(p.get("unifiedStandardStart")),
                           deadline=_date(p.get("unifiedStandardEnd"))))
        pageno += 1
        if len(found) >= total:
            break
    return total or 0
