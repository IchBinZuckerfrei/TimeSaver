"""GIZ (Deutsche Gesellschaft fuer Internationale Zusammenarbeit) vacancies from jobs.giz.de.

The portal is a milch & zucker "BeeSite" job board; its list is filled by a public JSON search API
(https://giz-beesite-production-gjb.app.beesite.de/search/, the one the page's own JavaScript calls,
no token: GET ?data=<JSON request>, paged with FirstItem / CountItem). One request returns every
listed posting (about 50) with title, locations, job category, career level, schedule, contract type,
publication start and end date. No posting text in the list: describe() reads the posting page
(index.php?ac=jobad&id=N), whose schema.org JobPosting JSON-LD carries the full description.
Quirks:
- Dates only, no closing time and no time zone (PublicationEndDate): deadline = that date.
- Many internships / Referendariat stays carry an end date a year ahead; they are rolling calls.
- jobs.giz.de lists the postings of GIZ in Germany and the internationally recruited ("Auslands-
  mitarbeiter/-in", ZFD / CPS advisers) and short-term posts abroad; national (local) staff of the
  country offices are recruited on project sites and are not on this portal, so no posting is
  labelled as national staff. The career level is kept as the grade: Praktikum, Ausbildung,
  Inlandsmitarbeiter/-in (Germany-based), Auslandsmitarbeiter/-in (posted abroad), ZFD-Fachkraft,
  Kurzzeit-Einsatz Entwicklungshelfer.
- The text is German, English or French (the title's language is the posting's), whatever the
  interface language; the API request is made in German.
"""
import html
import json
import re

from scraper.common import TIMEOUT, html_text, job, session

ORG = "GIZ"
API = "https://giz-beesite-production-gjb.app.beesite.de/search/"
SITE = "https://jobs.giz.de/index.php?ac=jobad&id="
FIELDS = ["ID", "PositionID", "PositionTitle", "PositionURI", "PositionLocation.CountryName",
          "PositionLocation.CityName", "JobCategory.Name", "PublicationStartDate", "PublicationEndDate",
          "CareerLevel.Name", "PositionOfferingType.Name", "PositionSchedule.Name"]
PAGE = 50


def _names(v):
    return [x.get("Name") for x in v or [] if x.get("Name")]


def fetch():
    out, seen, first, total = [], set(), 1, None
    while total is None or first <= total:
        req = {"LanguageCode": "DE",
               "SearchParameters": {"FirstItem": first, "CountItem": PAGE,
                                    "Sort": [{"Criterion": "PublicationStartDate", "Direction": "DESC"}],
                                    "MatchedObjectDescriptor": FIELDS},
               "SearchCriteria": []}
        r = session.get(API, params={"data": json.dumps(req)}, timeout=TIMEOUT)
        r.raise_for_status()
        res = r.json()["SearchResult"]
        total = res["SearchResultCountAll"]
        items = res["SearchResultItems"]
        if not items:
            break
        first += len(items)
        for it in items:
            d = it["MatchedObjectDescriptor"]
            jid = str(d["ID"])
            if jid in seen:
                continue
            seen.add(jid)
            places = []
            for p in d.get("PositionLocation") or []:
                place = ", ".join(x for x in (p.get("CityName"), p.get("CountryName")) if x)
                if place and place not in places:
                    places.append(place)
            out.append(job(ORG, jid, d.get("PositionTitle"), SITE + jid,
                           location="; ".join(places),
                           grade=", ".join(_names(d.get("CareerLevel")) + _names(d.get("PositionOfferingType"))),
                           unit=", ".join(_names(d.get("JobCategory"))),
                           posted=d.get("PublicationStartDate") or "",
                           deadline=d.get("PublicationEndDate") or ""))
    return out


def describe(j):
    r = session.get(j["url"], timeout=TIMEOUT)
    r.raise_for_status()
    for m in re.finditer(r'<script type="application/ld\+json"[^>]*>(.*?)</script>', r.text, re.S):
        try:
            data = json.loads(m.group(1))
        except ValueError:
            continue
        for p in data if isinstance(data, list) else [data]:
            if isinstance(p, dict) and p.get("description"):
                return html_text(html.unescape(p["description"]))
    return ""

