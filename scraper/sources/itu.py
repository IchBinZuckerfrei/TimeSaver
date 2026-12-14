"""ITU careers -- jobs.itu.int (SAP SuccessFactors Recruiting Marketing career site).

The search results page lists every posting (each vacancy appears twice, in
English and in French) but carries no deadline or grade, so each posting's
detail page is fetched once to read vacancy notice no., grade, sector,
duty station and deadline. English versions are kept; French-only notices are
kept as-is.

Closing time: the deadline field is labelled "Application deadline (Midnight Geneva
Time)" / "(Minuit heure de Genève)", so when it comes from that field deadline_at is
23:59 Geneva time on that date (schema.org validThrough is the same moment, 00:00 of
the next day).
"""
import re
import time
from urllib.parse import urljoin

from bs4 import BeautifulSoup

from scraper.common import TIMEOUT, iso_date, job, local_instant, session

ORG = "ITU"
BASE = "https://jobs.itu.int"
SEARCH = BASE + "/search/?q=&locale=en_US&startrow={}"
TZ = "Europe/Zurich"  # Geneva time (IANA has no Europe/Geneva zone)

FR_MONTHS = {"janvier": "January", "février": "February", "fevrier": "February",
             "mars": "March", "avril": "April", "mai": "May", "juin": "June",
             "juillet": "July", "août": "August", "aout": "August",
             "septembre": "September", "octobre": "October",
             "novembre": "November", "décembre": "December", "decembre": "December"}

LABELS = {
    "notice": ("Vacancy notice no:", "Numéro de l'avis de vacance:"),
    "sector": ("Sector:", "Secteur:"),
    "dept": ("Department:", "Département:"),
    "station": ("Duty station:", "Lieu d'affectation:"),
    "country": ("Country of contract:", "Pays du contrat:"),
    "grade": ("Grade:",),
    "contract": ("Type of contract:", "Type de contrat:"),
    "deadline": ("Application deadline (Midnight Geneva Time):",
                 "Date limite de candidature (Minuit heure de Genève)",
                 "Date limite de candidature (Minuit heure de Genève):"),
}


def _list():
    rows, start, total = [], 0, None
    while total is None or start < total:
        r = session.get(SEARCH.format(start), timeout=TIMEOUT)
        r.raise_for_status()
        soup = BeautifulSoup(r.text, "lxml")
        if total is None:
            lab = soup.select_one(".paginationLabel")
            nums = re.findall(r"\d+", lab.get_text(" ", strip=True)) if lab else []
            total = int(nums[-1]) if nums else 0
        page = soup.select("tr.data-row")
        if not page:
            break
        for tr in page:
            a = tr.select_one("a.jobTitle-link")
            loc = tr.select_one("td.colLocation .jobLocation")
            dept = tr.select_one("td.colDepartment .jobDepartment")
            date = tr.select_one("td.colDate .jobDate")
            rows.append({
                "href": urljoin(BASE, a["href"]),
                "title": a.get_text(" ", strip=True),
                "location": loc.get_text(" ", strip=True) if loc else "",
                "facility": dept.get_text(" ", strip=True) if dept else "",
                "posted": iso_date(date.get_text(" ", strip=True)) if date else "",
            })
        start += len(page)
    return rows


def _detail(url):
    r = session.get(url, timeout=TIMEOUT)
    r.raise_for_status()
    soup = BeautifulSoup(r.text, "lxml")
    lang = (soup.find("html") or {}).get("lang", "") or ""
    parts = [p.strip() for p in soup.get_text("|", strip=True).split("|")]
    info = {"lang": lang[:2].lower()}
    for key, labels in LABELS.items():
        for i, p in enumerate(parts[:-1]):
            if p in labels:
                val = parts[i + 1]
                if not val.startswith("[["):
                    info[key] = val
                break
    vt = soup.select_one('[itemprop="validThrough"]')
    info["valid_through"] = vt.get("content", "") if vt else ""
    return info


def _deadline(text):
    if not text:
        return ""
    t = text.lower()
    for fr, en in FR_MONTHS.items():
        t = t.replace(fr, en.lower())
    return iso_date(t.title())


def _grade(info, row):
    g = (info.get("grade") or "").strip()
    if g:
        m = re.match(r"^([A-Z]+)\.?\s*-?\s*(\d+)$", g.upper())
        return f"{m.group(1)}-{m.group(2)}" if m else g
    c = (info.get("contract") or "").lower()
    if "consult" in c or row["facility"] == "SSA":
        return "Consultant"
    if "intern" in c or "stag" in c or row["facility"].lower() == "internship":
        return "Intern"
    return info.get("contract") or ""


def fetch():
    by_notice = {}
    order = []
    for row in _list():
        try:
            info = _detail(row["href"])
        except Exception:
            info = {}
        time.sleep(0.3)
        jid = re.search(r"/(\d+)/?$", row["href"])
        key = info.get("notice") or (jid.group(1) if jid else row["href"])
        is_en = info.get("lang", "en") == "en"
        if key in by_notice and not is_en:
            continue  # keep the English version already stored
        if key not in by_notice:
            order.append(key)
        unit = " / ".join(x for x in (info.get("sector"), info.get("dept")) if x)
        station = info.get("station")
        country = info.get("country")
        location = row["location"] or ", ".join(x for x in (station, country) if x)
        deadline = _deadline(info.get("deadline", ""))
        # the field's label states the rule: midnight (end of day) Geneva time
        deadline_at = local_instant(deadline, "23:59", TZ) if deadline else ""
        deadline = deadline or iso_date(info.get("valid_through", "")[:10])
        by_notice[key] = job(
            ORG, key, row["title"], row["href"], location=location,
            grade=_grade(info, row), unit=unit, posted=row["posted"],
            deadline=deadline, deadline_at=deadline_at)
    return [by_notice[k] for k in order]
