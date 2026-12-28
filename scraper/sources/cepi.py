"""CEPI (Coalition for Epidemic Preparedness Innovations) - Salesforce Visualforce job list.

cepi.net/careers links to cepi.my.salesforce-sites.com/careers/xcdrecruit__ExternalPositions,
a server-rendered table: Job title, Vacancy reference, Department, Company (the employing
entity: CEPI NO / CEPI UK / CEPI US) and Close date (M/D/YYYY). The title links are Visualforce
form postbacks, so a posting has no URL of its own and no description can be fetched with a
plain GET; every job links to the list, and describe() returns nothing (the job is then shown
without a summary).
"""
import re

from scraper.common import get, iso_date, job, soup, text

ORG = "CEPI"
URL = "https://cepi.my.salesforce-sites.com/careers/xcdrecruit__ExternalPositions"
# employing entity -> country of that CEPI office (Oslo, London, Washington DC)
ENTITY = {"CEPI NO": "Norway", "CEPI UK": "United Kingdom", "CEPI US": "United States"}


def describe(job):
    return ""  # the list's links are form postbacks; there is no posting page to read


def fetch():
    s = soup(get(URL).text)
    out = []
    for table in s.select("table"):
        labels = [text(th).lower() for th in table.select("thead th")]
        if "vacancy reference" not in labels:
            continue
        for tr in table.select("tbody tr"):
            cells = tr.find_all("td", recursive=False)
            if len(cells) < len(labels) - 1:
                continue
            f = {labels[i]: text(td) for i, td in enumerate(cells) if i < len(labels)}
            title = f.get("job title", "")
            ref = f.get("vacancy reference", "")
            if not title or not ref:
                continue
            company = f.get("company", "")
            out.append(job(ORG, ref, title, URL,
                           location=ENTITY.get(company, company),
                           unit=f.get("department", ""),
                           deadline=iso_date(f.get("close date", ""))))  # M/D/YYYY
            if re.search(r"(?i)spontaneous|expressions? of interest", title):
                out[-1]["standing"] = True  # kept (the user's rule): run.standing_deadline
        break
    return out
