"""Rystad Energy - Workable public widget API (account: rystad-energy).

The careers page (rystadenergy.com/career) embeds the Workable board apply.workable.com/rystad-energy/.
The widget endpoint returns every published job in one response (no pagination);
with details=true each job also carries its full description HTML (Rystad puts
requirements and benefits inside it too).
Workable exposes no closing date."""
from scraper.common import session, job, iso_date, TIMEOUT

ORG = "Rystad Energy"
API = "https://apply.workable.com/api/v1/widget/accounts/rystad-energy"


def _location(j):
    locs = [l for l in (j.get("locations") or []) if not l.get("hidden")]
    if not locs:
        locs = [{"city": j.get("city"), "country": j.get("country")}]
    names = []
    for l in locs:
        name = ", ".join(x for x in (l.get("city"), l.get("country")) if x)
        if name and name not in names:
            names.append(name)
    loc = "; ".join(names)
    if j.get("telecommuting"):
        loc = (loc + " (remote)").strip()
    return loc


def fetch():
    r = session.get(API, params={"details": "true"}, timeout=TIMEOUT)
    r.raise_for_status()
    out = []
    for j in r.json().get("jobs", []):
        grade = " · ".join(x for x in (j.get("experience"), j.get("employment_type")) if x)
        out.append(job(ORG, j["shortcode"], j.get("title", ""),
                       j.get("url") or "https://apply.workable.com/rystad-energy/j/%s/" % j["shortcode"],
                       location=_location(j), grade=grade, unit=j.get("department") or "",
                       posted=iso_date(j.get("published_on") or j.get("created_at") or ""),
                       description=j.get("description") or ""))
    return out
