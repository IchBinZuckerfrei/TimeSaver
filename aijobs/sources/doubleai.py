"""doubleAI (AA-I Technologies, Amnon Shashua and Shai Shalev-Shwartz) - its site's CMS API
(doubleai.com/api/careers, JSON; roles at doubleai.com/careers/<slug>). Watch list."""
from scraper.boards import roles
from scraper.common import get, iso_date, job

ORG = "doubleAI"
SITE = "https://www.doubleai.com"
META = {"id", "_order", "archived", "updatedBy", "generateSlug", "slug", "isOpen", "createdAt",
        "updatedAt", "publishedAt", "_status"}


def _text(v) -> str:
    """The posting's text fields (about, responsibilities, requirements ...) in order."""
    if isinstance(v, str):
        return v
    if isinstance(v, dict):
        return "\n".join(_text(x) for k, x in v.items() if k not in META)
    if isinstance(v, list):
        return "\n".join(_text(x) for x in v)
    return ""


def fetch():
    out = []
    for d in get(SITE + "/api/careers", params={"limit": 100}).json().get("docs") or []:
        if d.get("archived") or d.get("isOpen") is False:
            continue
        loc = d.get("location") or ""
        out.append(job(ORG, str(d.get("slug") or d["id"]), d.get("title", ""),
                       "%s/careers/%s" % (SITE, d.get("slug") or d["id"]),
                       location=loc + (", Israel" if loc and "Israel" not in loc else ""),
                       grade=d.get("employmentType") or "", unit=d.get("department") or "",
                       posted=iso_date(d.get("publishedAt") or d.get("createdAt") or ""),
                       description=_text({k: v for k, v in d.items() if k not in
                                          ("title", "department", "location", "employmentType",
                                           "workplaceType")})))
    return roles(ORG, out)
