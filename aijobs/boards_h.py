"""Adapters for hosted job boards used by the think-tank sources (agent H): Recruitee and JazzHR."""
from scraper.common import TIMEOUT, get, job, session, soup, text


def recruitee(org: str, slug: str) -> list:
    """Recruitee public offers API (<slug>.recruitee.com/api/offers/, no key). Returns every
    published offer with its description and requirements as HTML; close_at is set only when the
    employer entered a closing date (a UTC timestamp, kept as the posting's date)."""
    r = session.get("https://%s.recruitee.com/api/offers/" % slug, timeout=TIMEOUT)
    r.raise_for_status()
    out = []
    for o in r.json()["offers"]:
        if o.get("status") not in (None, "published"):
            continue
        loc = o.get("location") or ""
        if o.get("remote") and "remote" not in loc.lower():
            loc = (loc + " (remote)").strip()
        desc = "\n".join(x for x in (o.get("description"), o.get("requirements")) if x)
        out.append(job(org, o.get("slug") or str(o["id"]), o.get("title", ""),
                       o.get("careers_url") or "https://%s.recruitee.com/o/%s" % (slug, o["slug"]),
                       location=loc, unit=o.get("department") or "",
                       posted=(o.get("published_at") or "")[:10],
                       deadline=(o.get("close_at") or "")[:10], description=desc))
    return out


def jazzhr(org: str, sub: str) -> list:
    """JazzHR (applytojob.com) career page <sub>.applytojob.com/apply: server-rendered list of
    li.list-group-item (title link, then location and department). The list has no dates and no
    description; use jazzhr_describe() as the module's describe()."""
    s = soup(get("https://%s.applytojob.com/apply" % sub).text)
    items = s.select("h3.list-group-item-heading a")
    if not items and "list-group" not in str(s):
        raise RuntimeError("JazzHR career page layout changed: %s" % sub)
    out = []
    for a in items:
        li = a.find_parent("li", class_="list-group-item")
        bits = [text(x) for x in li.select("ul.list-inline li")] if li else []
        href = a["href"]
        out.append(job(org, href.rstrip("/").split("/")[-2] if href.rstrip("/").count("/") > 4 else href,
                       text(a), href, location=bits[0] if bits else "",
                       unit=bits[1] if len(bits) > 1 else ""))
    return out


def jazzhr_describe(j: dict) -> str:
    s = soup(get(j["url"]).text)
    return text(s.select_one("#job-description") or s.select_one(".job-details"))
