"""William and Flora Hewlett Foundation - ClearCompany careers site (hewlett.clearcompany.com).

hewlett.org/careers/ embeds ClearCompany's career-site widget (siteId 95d762c3-...), which reads the
public JSON endpoint careers-api.clearcompany.com/v1/<siteId> (no key): one page with every opening,
description HTML included, department, location and posted date; no closing date. The posting's own
page is the applyLink (.../careers/jobs/<id>/apply)."""
from scraper.boards import roles
from scraper.common import get, html_text, iso_date, job

ORG = "Hewlett Foundation"
SITE = "95d762c3-df88-59f5-0068-080dc093981b"
API = "https://careers-api.clearcompany.com/v1/" + SITE


def fetch():
    data = get(API).json()
    if "results" not in data:
        raise RuntimeError("Hewlett (ClearCompany): unexpected response %s" % list(data))
    out = []
    for r in data["results"]:
        out.append(job(ORG, r["id"], (r.get("positionTitle") or "").strip(), r["applyLink"],
                       location=(r.get("location") or "").replace(" CA", ", CA").strip(),
                       unit=r.get("departmentName") or "",
                       posted=iso_date((r.get("postedDate") or "")[:10]),
                       description=html_text(r.get("description") or "")))
    return roles(ORG, out)
