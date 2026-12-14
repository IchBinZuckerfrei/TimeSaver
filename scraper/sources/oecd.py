"""OECD - SmartRecruiters public postings API (company OECD; also carries IEA/ITF/NEA roles).

Each vacancy is usually posted twice (English + French job ads sharing a refNumber);
we keep one per refNumber, preferring the default (English) ad. Deadlines are only
in the job-ad text, so we fetch each posting's detail (~10 requests). The same
sentence usually gives the time and zone ('23h59 on 3 January 2027 (Paris time)',
'midnight ... (Paris time)', '23h59 (CET)'); deadline_at is set only when it does.
The same detail's jobAd sections are passed on as the job description.
"""
import re
from datetime import datetime

from scraper.common import session, job, iso_date, local_instant, TIMEOUT

ORG = "OECD"
API = "https://api.smartrecruiters.com/v1/companies/OECD/postings"


def _custom(p, label):
    for f in p.get("customField") or []:
        if f.get("fieldLabel") == label:
            return f.get("valueLabel") or ""
    return ""


FR_MONTHS = {"janvier": "January", "février": "February", "fevrier": "February",
             "mars": "March", "avril": "April", "mai": "May", "juin": "June",
             "juillet": "July", "août": "August", "aout": "August",
             "septembre": "September", "octobre": "October",
             "novembre": "November", "décembre": "December", "decembre": "December"}
PARIS = "Europe/Paris"
# closing time stated in the sentence: '23h59', '23 h 59', '23:59', '11:59 pm', 'midnight'
TIME = re.compile(r"(?i)\b(23\s*h\s*59|23:59|11:59\s*p\.?m|midnight|minuit)\b")
# zone stated in the sentence: '(Paris time)', '(heure de Paris)', 'CET' / 'CEST'
ZONE = re.compile(r"(?i)\b(paris time|heure de paris|CEST|CET)\b")


def _deadline(detail, posted):
    """(date, instant): closing date from the ad text ('no later than ... 3 January
    2027' / 'au plus tard le 3 janvier 2027'), with deadline_at only when that sentence
    states both a time (23h59 / midnight) and Paris time / CET. Falls back to
    unpublishOn (date only) when the text is missing or obviously wrong."""
    sections = (detail.get("jobAd") or {}).get("sections") or {}
    text = " ".join(str((s or {}).get("text", "")) for s in sections.values())
    text = re.sub(r"<[^>]+>", " ", text).replace("&#xa0;", " ").replace("&nbsp;", " ")
    text = " ".join(text.replace("\xa0", " ").split())
    unpub = iso_date(detail.get("unpublishOn") or "")
    m = re.search(r"(?i)(no later than|au plus tard)(.{0,120})", text)
    if m:
        clause = re.split(r"(?<=[a-z\)])\.\s", m.group(2))[0]
        d = re.search(r"(\d{1,2})\s+([^\W\d_]+)\s+(\d{4})", clause)
        if d:
            month = FR_MONTHS.get(d.group(2).lower(), d.group(2))
            iso = iso_date("%s %s %s" % (d.group(1), month, d.group(3)))
            if iso and posted and iso < posted:
                # year typo ('3 January 2026' in a December 2026 ad): trust the next
                # year only when unpublishOn confirms that date
                nxt = iso_date("%s %s %d" % (d.group(1), month, int(d.group(3)) + 1))
                iso = nxt if nxt and nxt == unpub else ""
            if iso:
                at = ""
                if TIME.search(clause) and ZONE.search(clause):
                    at = local_instant(iso, "23:59", PARIS)  # midnight = end of that day
                return iso, at
    return unpub, ""


def _description(detail):
    """jobAd sections (company description, job description, qualifications, additional
    information) as one HTML string, each under its own heading."""
    sections = (detail.get("jobAd") or {}).get("sections") or {}
    parts = []
    for key in ("companyDescription", "jobDescription", "qualifications", "additionalInformation"):
        s = sections.get(key) or {}
        if (s.get("text") or "").strip():
            parts.append("<h3>%s</h3>%s" % (s.get("title") or "", s["text"]))
    return "\n".join(parts)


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
        deadline = deadline_at = description = ""
        try:
            d = session.get(p.get("ref") or "%s/%s" % (API, p["id"]), timeout=TIMEOUT)
            d.raise_for_status()
            det = d.json()
            url = det.get("postingUrl") or url
            deadline, deadline_at = _deadline(det, posted)
            description = _description(det)
        except Exception:
            pass  # detail is optional; keep the listing row
        brand = _custom(p, "Brands")
        directorate = _custom(p, "Directorate")
        unit = directorate if brand in ("", "OECD", directorate) else "%s (%s)" % (directorate, brand)
        out.append(job(ORG, key, p.get("name", ""), url,
                       location=(p.get("location") or {}).get("fullLocation", ""),
                       grade=_custom(p, "Grade"), unit=unit,
                       posted=posted, deadline=deadline, deadline_at=deadline_at,
                       description=description))
    return out
