"""OECD - SmartRecruiters public postings API (company OECD; also carries IEA/ITF/NEA roles).

Each vacancy is usually posted twice (English + French job ads sharing a refNumber);
we keep one per refNumber, preferring the default (English) ad. Deadlines are only
in the job-ad text, so we fetch each posting's detail (~10 requests).
"""
import re
from datetime import datetime

from scraper.common import session, job, iso_date, TIMEOUT

ORG = "OECD"
API = "https://api.smartrecruiters.com/v1/companies/OECD/postings"


def _custom(p, label):
    for f in p.get("customField") or []:
        if f.get("fieldLabel") == label:
            return f.get("valueLabel") or ""
    return ""


def _deadline(detail, posted):
    """Closing date from the ad text ('no later than ... 3 January 2027'); fall back
    to unpublishOn when the text is missing or obviously wrong (before posting)."""
    sections = (detail.get("jobAd") or {}).get("sections") or {}
    text = " ".join(str((s or {}).get("text", "")) for s in sections.values())
    text = re.sub(r"<[^>]+>", " ", text).replace("&#xa0;", " ").replace("&nbsp;", " ")
    m = re.search(r"(?is)no later than(.{0,120})", text)
    if m:
        d = re.search(r"(\d{1,2})\s+([A-Za-z]+)\s+(\d{4})", m.group(1))
        if d:
            iso = iso_date(" ".join(d.groups()))
            if iso and (not posted or iso >= posted):
                return iso
    unpub = detail.get("unpublishOn") or ""
    return iso_date(unpub) if unpub else ""


def fetch():
    postings, offset = [], 0
    while True:
        r = session.get(API, params={"limit": 100, "offset": offset}, timeout=TIMEOUT)
        r.raise_for_status()
        data = r.json()
        content = data.get("content") or []
        postings += content
        offset += len(content)
        if not content or offset >= data.get("totalFound", 0):
            break

    best = {}
    for p in postings:
        key = p.get("refNumber") or p["id"]
        cur = best.get(key)
        is_en = (p.get("language") or {}).get("code", "").startswith("en")
        score = (bool(p.get("defaultJobAd")), is_en)
        if cur is None or score > cur[0]:
            best[key] = (score, p)

    out = []
    for key, (_, p) in best.items():
        posted = iso_date(p.get("releasedDate") or "")
        url = "https://jobs.smartrecruiters.com/OECD/%s" % p["id"]
        deadline = ""
        try:
            d = session.get(p.get("ref") or "%s/%s" % (API, p["id"]), timeout=TIMEOUT)
            d.raise_for_status()
            det = d.json()
            url = det.get("postingUrl") or url
            deadline = _deadline(det, posted)
        except Exception:
            pass  # detail is optional; keep the listing row
        brand = _custom(p, "Brands")
        directorate = _custom(p, "Directorate")
        unit = directorate if brand in ("", "OECD", directorate) else "%s (%s)" % (directorate, brand)
        out.append(job(ORG, key, p.get("name", ""), url,
                       location=(p.get("location") or {}).get("fullLocation", ""),
                       grade=_custom(p, "Grade"), unit=unit,
                       posted=posted, deadline=deadline))
    return out
