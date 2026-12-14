"""ILO - SAP SuccessFactors career site (jobs.ilo.org), "Unify" search UI.

The page loads results from POST /services/recruiting/v1/jobs (JSON), which needs
the session cookie + CSRF token embedded in the search page.
Fields: id = requisition id, filter4 = grade, filter6 = job type, filter3 = contract type,
unifiedStandardStart / End = posting start / end (dd/mm/yyyy in en_GB/fr_FR, d/m/yy in es_ES).

Closing time: each vacancy page labels its deadline with the rule, e.g.
"Application deadline (midnight Geneva time): 04 January 2027", "(midnight local time)",
"Date de clôture (minuit, l'heure de Dakar)", "Fecha de cierre (medianoche hora local)".
We read that label from the posting page (one request per job): a named city gives the
zone; "local time" means the duty station. deadline_at = 23:59 that day in that zone,
set only when the zone is known and the page date agrees (within a day) with the API
end date; the API date can be the following day (system closes at 00:00).
"""
import re
import unicodedata
from datetime import datetime

from bs4 import BeautifulSoup

from scraper.common import TIMEOUT, job, local_instant, pmap, session

ORG = "ILO"
BASE = "https://jobs.ilo.org"
LOCALE = "en_GB"
# Each posting lives in one or more locales; a search only returns jobs posted in its
# locale, so French- and Spanish-only vacancies need their own sweep.
LOCALES = ("en_GB", "fr_FR", "es_ES")


def _date(text):
    for fmt in ("%d/%m/%Y", "%d/%m/%y"):  # es_ES renders d/m/yy
        try:
            return datetime.strptime((text or "").strip(), fmt).strftime("%Y-%m-%d")
        except ValueError:
            pass
    return ""


def _squash(text):
    """lowercase, no accents, no spaces/hyphens/apostrophes (the pages often split words)."""
    t = unicodedata.normalize("NFKD", text or "").encode("ascii", "ignore").decode().lower()
    return re.sub(r"[\s\-'.,]+", "", t)


# city (squashed, as written in labels or jobLocationShort) -> IANA zone
CITY_TZ = {
    "geneva": "Europe/Zurich", "geneve": "Europe/Zurich", "ginebra": "Europe/Zurich",
    "turin": "Europe/Rome", "torino": "Europe/Rome", "rome": "Europe/Rome", "roma": "Europe/Rome",
    "brussels": "Europe/Brussels", "bruxelles": "Europe/Brussels", "paris": "Europe/Paris",
    "berlin": "Europe/Berlin", "lisbon": "Europe/Lisbon", "lisbonne": "Europe/Lisbon",
    "madrid": "Europe/Madrid", "london": "Europe/London", "budapest": "Europe/Budapest",
    "ankara": "Europe/Istanbul", "istanbul": "Europe/Istanbul", "kyiv": "Europe/Kyiv",
    "kiev": "Europe/Kyiv", "moscow": "Europe/Moscow", "moscou": "Europe/Moscow",
    "moscu": "Europe/Moscow", "tbilisi": "Asia/Tbilisi", "yerevan": "Asia/Yerevan",
    "baku": "Asia/Baku", "bishkek": "Asia/Bishkek", "dushanbe": "Asia/Dushanbe",
    "tashkent": "Asia/Tashkent", "ashkhabad": "Asia/Ashgabat", "ashgabat": "Asia/Ashgabat",
    "almaty": "Asia/Almaty", "astana": "Asia/Almaty",
    "beirut": "Asia/Beirut", "beyrouth": "Asia/Beirut", "amman": "Asia/Amman",
    "damascus": "Asia/Damascus", "baghdad": "Asia/Baghdad", "erbil": "Asia/Baghdad",
    "jerusalem": "Asia/Jerusalem", "gaza": "Asia/Gaza", "riyadh": "Asia/Riyadh",
    "kuwait": "Asia/Kuwait", "doha": "Asia/Qatar", "sanaa": "Asia/Aden", "aden": "Asia/Aden",
    "cairo": "Africa/Cairo", "lecaire": "Africa/Cairo", "elcairo": "Africa/Cairo",
    "algiers": "Africa/Algiers", "alger": "Africa/Algiers", "tunis": "Africa/Tunis",
    "rabat": "Africa/Casablanca", "tripoli": "Africa/Tripoli", "khartoum": "Africa/Khartoum",
    "portsudan": "Africa/Khartoum", "juba": "Africa/Juba", "addisababa": "Africa/Addis_Ababa",
    "nairobi": "Africa/Nairobi", "mogadishu": "Africa/Mogadishu", "kampala": "Africa/Kampala",
    "kigali": "Africa/Kigali", "daressalaam": "Africa/Dar_es_Salaam", "dodoma": "Africa/Dar_es_Salaam",
    "lusaka": "Africa/Lusaka", "harare": "Africa/Harare", "pretoria": "Africa/Johannesburg",
    "johannesburg": "Africa/Johannesburg", "maputo": "Africa/Maputo", "lilongwe": "Africa/Blantyre",
    "antananarivo": "Indian/Antananarivo", "kinshasa": "Africa/Kinshasa", "abuja": "Africa/Lagos",
    "lagos": "Africa/Lagos", "accra": "Africa/Accra", "abidjan": "Africa/Abidjan",
    "dakar": "Africa/Dakar", "yaounde": "Africa/Douala", "niamey": "Africa/Niamey",
    "bamako": "Africa/Bamako", "ouagadougou": "Africa/Ouagadougou", "conakry": "Africa/Conakry",
    "freetown": "Africa/Freetown", "monrovia": "Africa/Monrovia", "lome": "Africa/Lome",
    "cotonou": "Africa/Porto-Novo", "ndjamena": "Africa/Ndjamena", "libreville": "Africa/Libreville",
    "kabul": "Asia/Kabul", "islamabad": "Asia/Karachi", "karachi": "Asia/Karachi",
    "lahore": "Asia/Karachi", "newdelhi": "Asia/Kolkata", "delhi": "Asia/Kolkata",
    "kathmandu": "Asia/Kathmandu", "colombo": "Asia/Colombo", "dhaka": "Asia/Dhaka",
    "coxsbazar": "Asia/Dhaka", "yangon": "Asia/Yangon", "bangkok": "Asia/Bangkok",
    "vientiane": "Asia/Vientiane", "phnompenh": "Asia/Phnom_Penh", "hanoi": "Asia/Bangkok",
    "jakarta": "Asia/Jakarta", "dili": "Asia/Dili", "manila": "Asia/Manila",
    "beijing": "Asia/Shanghai", "tokyo": "Asia/Tokyo", "suva": "Pacific/Fiji",
    "portmoresby": "Pacific/Port_Moresby", "mounthagen": "Pacific/Port_Moresby",
    "apia": "Pacific/Apia",
    "washington": "America/New_York", "newyork": "America/New_York",
    "mexico": "America/Mexico_City", "guatemala": "America/Guatemala",
    "tegucigalpa": "America/Tegucigalpa", "sansalvador": "America/El_Salvador",
    "managua": "America/Managua", "sanjose": "America/Costa_Rica", "panama": "America/Panama",
    "portauprince": "America/Port-au-Prince", "santodomingo": "America/Santo_Domingo",
    "portofspain": "America/Port_of_Spain", "kingston": "America/Jamaica",
    "bogota": "America/Bogota", "caracas": "America/Caracas", "quito": "America/Guayaquil",
    "lima": "America/Lima", "lapaz": "America/La_Paz", "santiago": "America/Santiago",
    "buenosaires": "America/Argentina/Buenos_Aires", "montevideo": "America/Montevideo",
    "asuncion": "America/Asuncion", "brasilia": "America/Sao_Paulo",
}
_CITIES = sorted(CITY_TZ, key=len, reverse=True)  # longest first ('sanjose' before 'san...')

_MONTHS = {}
for _i, _names in enumerate((
        ("january", "janvier", "enero"), ("february", "fevrier", "febrero"),
        ("march", "mars", "marzo"), ("april", "avril", "abril"), ("may", "mai", "mayo"),
        ("june", "juin", "junio"), ("july", "juillet", "julio"), ("august", "aout", "agosto"),
        ("september", "septembre", "septiembre", "setiembre"),
        ("october", "octobre", "octubre"), ("november", "novembre", "noviembre"),
        ("december", "decembre", "diciembre")), 1):
    for _n in _names + (_names[0][:3],):
        _MONTHS[_n] = _i
_MONTH_NAMES = sorted(_MONTHS, key=len, reverse=True)

# "(midnight Geneva time):", "( minuit, l'heure de Dakar ):", "(medianoche hora local):"
_LABEL = re.compile(r"\(([^()]{0,80})\)\s*:\s*([^:]{0,40})")


def _city_tz(text):
    sq = _squash(text)
    return next((CITY_TZ[c] for c in _CITIES if c in sq), "")


def _page_date(text, api):
    """Date written after the label ('05 January 2027', '19 décembre', '20 -Dec-2026',
    '22-12-2026', '2 de enero de 2027', '15 D ec ember'), resolved against the API end
    date (pages have year typos or omit the year); '' unless within a day of it."""
    cands = []
    m = re.match(r"\s*(\d{1,2})\s*[-/.]\s*(\d{1,2})\s*[-/.]\s*(\d{4})", text)
    if m:
        day, month, year = int(m.group(1)), int(m.group(2)), int(m.group(3))
    else:
        sq = _squash(text)
        m = re.match(r"\d{1,2}", sq)
        if not m:
            return ""
        day, rest = int(m.group(0)), sq[m.end():]
        if rest.startswith("de") and not rest.startswith("dec"):
            rest = rest[2:]  # Spanish '2 de enero de 2027'
        name = next((n for n in _MONTH_NAMES if rest.startswith(n)), "")
        if not name:
            return ""
        month = _MONTHS[name]
        y = re.match(r"(?:de)?(\d{4})", rest[len(name):])
        year = int(y.group(1)) if y else 0
    if not api:
        years = [year] if year else []
    else:
        a = int(api[:4])
        years = ([year] if year else []) + [a - 1, a, a + 1]
    for yr in years:
        try:
            cands.append(datetime(yr, month, day))
        except ValueError:
            pass
    if not cands:
        return ""
    if not api:
        return cands[0].strftime("%Y-%m-%d")
    ref = datetime.strptime(api, "%Y-%m-%d")
    best = min(cands, key=lambda d: abs((d - ref).days))
    return best.strftime("%Y-%m-%d") if abs((best - ref).days) <= 1 else ""


def _closing(args):
    """(deadline, deadline_at) from the posting page; ('', '') if it can't be read."""
    url, city, api = args
    try:
        r = session.get(url, timeout=TIMEOUT)
        r.raise_for_status()
    except Exception:
        return "", ""
    page = " ".join(BeautifulSoup(r.text, "lxml").get_text(" ").split())
    for m in _LABEL.finditer(page):
        rule = _squash(m.group(1))
        if not any(w in rule for w in ("midnight", "minuit", "medianoche")):
            continue
        date = _page_date(m.group(2), api)
        if not date:
            return "", ""
        tz = _city_tz(m.group(1)) or (_city_tz(city) if "local" in rule else "")
        return date, (local_instant(date, "23:59", tz) if tz else "")
    return "", ""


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

    out, seen, cities = [], set(), []
    # The default (relevance) order is unstable across pages, so page through a
    # date-sorted list, then sweep a second sort order to fill any gaps from ties.
    for locale in LOCALES:
        found = set()
        for sort_by in ("date", "referencedate"):
            total = _sweep(locale, sort_by, headers, out, seen, found, cities)
            if len(found) >= total:
                break
    closing = pmap(_closing, [(j["url"], city, j["deadline"]) for j, city in zip(out, cities)],
                   workers=4)
    for j, (deadline, at) in zip(out, closing):
        if deadline:
            j["deadline"], j["deadline_at"] = deadline, at
    return out


def _sweep(locale, sort_by, headers, out, seen, found, cities):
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
            cities.append(loc.split(",")[0])  # duty station, for "midnight local time"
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
