"""Ashby with pay ranges. scraper/boards.ashby() doesn't request compensation and
scraper.common.job() has no pay field, so OpenAI's board is read here; the rest of the posting
is built the same way. Also SmartRecruiters, Gem, Rippling's ATS, Homerun, Comeet, Deel's ATS,
Scalis and ByteDance's own hiring system (jobs.bytedance.com, lifeattiktok.com)."""
import json
import re
import xml.etree.ElementTree as ET
from datetime import datetime, timezone

from scraper.boards import ASHBY_TYPES
from scraper.common import TIMEOUT, iso_date, job, session


def _pay(c: dict) -> str:
    """'$255K – $405K' from Ashby's compensation summary (equity and other components dropped)."""
    s = c.get("scrapeableCompensationSalarySummary") or c.get("compensationTierSummary") or ""
    return s.split(" • ")[0].strip()


def ashby(org: str, board: str) -> list:
    """Ashby public job board API (jobs.ashbyhq.com/<board>) with compensation; unlisted postings
    are skipped. Each job also gets "salary"."""
    r = session.get("https://api.ashbyhq.com/posting-api/job-board/" + board,
                    params={"includeCompensation": "true"}, timeout=TIMEOUT)
    r.raise_for_status()
    out = []
    for j in r.json().get("jobs", []):
        if j.get("isListed") is False:
            continue
        locs = [j.get("location") or ""] + [(l or {}).get("location") or ""
                                            for l in (j.get("secondaryLocations") or [])]
        loc = "; ".join(dict.fromkeys(x for x in locs if x))
        if j.get("isRemote") and "remote" not in loc.lower():
            loc = (loc + " (remote)").strip()
        kind = j.get("employmentType") or ""
        unit = " · ".join(dict.fromkeys(x for x in (j.get("department"), j.get("team")) if x))
        d = job(org, j["id"], j.get("title", ""),
                j.get("jobUrl") or "https://jobs.ashbyhq.com/%s/%s" % (board, j["id"]),
                location=loc, grade=ASHBY_TYPES.get(kind, kind), unit=unit,
                posted=iso_date(j.get("publishedAt") or ""),
                description=j.get("descriptionHtml") or j.get("descriptionPlain") or "")
        d["salary"] = _pay(j.get("compensation") or {})
        out.append(d)
    return out


GEM_TYPES = {"full_time": "Full-time", "part_time": "Part-time", "intern": "Intern",
             "internship": "Intern", "contract": "Contract", "temporary": "Temporary"}


def gem(org: str, board: str) -> list:
    """Gem public job board API (jobs.gem.com/<board>), with full descriptions."""
    r = session.get("https://api.gem.com/job_board/v0/%s/job_posts/" % board, timeout=TIMEOUT)
    r.raise_for_status()
    out = []
    for p in r.json():
        locs = [(p.get("location") or {}).get("name") or ""] + [
            ((o or {}).get("location") or {}).get("name") or "" for o in p.get("offices") or []]
        loc = "; ".join(dict.fromkeys(x for x in locs if x))
        if p.get("location_type") == "remote" and "remote" not in loc.lower():
            loc = (loc + " (remote)").strip()
        kind = p.get("employment_type") or ""
        out.append(job(org, p["id"], (p.get("title") or "").strip(),
                       p.get("absolute_url") or "https://jobs.gem.com/%s/%s" % (board, p["id"]),
                       location=loc, grade=GEM_TYPES.get(kind, kind),
                       unit=" · ".join(d["name"] for d in p.get("departments") or [] if d.get("name")),
                       posted=iso_date(p.get("first_published_at") or ""),
                       description=p.get("content") or p.get("content_plain") or ""))
    return out


def rippling(org: str, board: str) -> list:
    """Rippling ATS public board API (ats.rippling.com/<board>/jobs), 100 a page. The list has no
    description; the posting page is server-rendered, so the default page_describe() reads it."""
    posts, page = {}, 0  # a posting is listed once per location
    while True:
        r = session.get("https://ats.rippling.com/api/v2/board/%s/jobs" % board,
                        params={"page": page, "pageSize": 100}, timeout=TIMEOUT)
        r.raise_for_status()
        d = r.json()
        for p in d.get("items") or []:
            posts.setdefault(p["id"], [p, []])[1].extend(p.get("locations") or [])
        page += 1
        if page >= (d.get("totalPages") or 0):
            break
    out = []
    for p, places in posts.values():
        locs = []
        for l in places:
            name, country = l.get("name") or "", l.get("country") or ""
            locs.append(name + (", " + country if country and country not in name else ""))
        loc = "; ".join(dict.fromkeys(x for x in locs if x))
        if any(l.get("workplaceType") == "REMOTE" for l in places) and "remote" not in loc.lower():
            loc = (loc + " (remote)").strip()
        out.append(job(org, p["id"], (p.get("name") or "").strip(),
                       p.get("url") or "https://ats.rippling.com/%s/jobs/%s" % (board, p["id"]),
                       location=loc, unit=(p.get("department") or {}).get("name") or ""))
    return out


def homerun(org: str, slug: str) -> list:
    """Homerun's public Atom feed (feed.homerun.co/<slug>; boards at <slug>.homerun.co), with
    department, location, type and the description."""
    r = session.get("https://feed.homerun.co/" + slug, timeout=TIMEOUT)
    r.raise_for_status()
    ns = {"a": "http://www.w3.org/2005/Atom"}
    out = []
    for e in ET.fromstring(r.content).findall("a:entry", ns):
        def text(path):
            return (e.findtext(path, default="", namespaces=ns) or "").strip()
        link = e.find("a:link", ns)
        out.append(job(org, text("a:id"), text("a:title"),
                       link.get("href") if link is not None else "https://%s.homerun.co/" % slug,
                       location=text("a:location/a:name"), grade=text("a:type/a:name"),
                       unit=text("a:department/a:name"), posted=iso_date(text("a:updated")[:10]),
                       description=text("a:description") or text("a:content")))
    return out


def comeet(org: str, company: str, token: str) -> list:
    """Comeet careers API (www.comeet.co/careers-api/2.0); the company uid and token are public in
    the company's careers page. details=true adds the description sections."""
    r = session.get("https://www.comeet.co/careers-api/2.0/company/%s/positions" % company,
                    params={"token": token, "details": "true"}, timeout=TIMEOUT)
    r.raise_for_status()
    out = []
    for p in r.json():
        loc = p.get("location") or {}
        where = loc.get("name") or ""
        if loc.get("is_remote") and "remote" not in where.lower():
            where = (where + " (remote)").strip()
        out.append(job(org, p["uid"], p.get("name", ""),
                       p.get("url_active_page") or p.get("url_comeet_hosted_page") or "",
                       location=where, grade=p.get("employment_type") or "",
                       unit=p.get("department") or "", posted=iso_date(p.get("time_updated") or ""),
                       description="\n".join("<h3>%s</h3>%s" % (d.get("name", ""), d.get("value") or "")
                                             for d in p.get("details") or [])))
    return out


def deel_ats(org: str, organization: str, board: str, slug: str) -> list:
    """Deel's own ATS (jobs.deel.com/<slug>): its guest API lists every published posting of a job
    board with the full description; the organization and board ids are in the careers page."""
    r = session.get("https://api-prod.letsdeel.com/deelapi/guest/ats/organizations/%s/job_boards/%s"
                    "/job_postings" % (organization, board), timeout=TIMEOUT)
    r.raise_for_status()
    out = []
    for p in r.json():
        jb = p.get("job") or {}
        locs = [((l or {}).get("location") or {}).get("name") or "" for l in jb.get("jobLocations") or []]
        loc = "; ".join(dict.fromkeys(x for x in locs if x))
        if jb.get("workArrangementEnum") == "REMOTE" and "remote" not in loc.lower():
            loc = (loc + " (remote)").strip()
        kinds = [((t or {}).get("employmentType") or {}).get("name") or ""
                 for t in jb.get("jobEmploymentTypes") or []]
        units = [((d or {}).get("department") or (d or {}).get("team") or {}).get("name") or ""
                 for d in (jb.get("jobDepartments") or []) + (jb.get("jobTeams") or [])]
        units = [x for x in units if x != "Org Department"]  # Deel's placeholder department
        out.append(job(org, p["id"], (p.get("title") or "").strip(),
                       "https://jobs.deel.com/%s/job-details/%s/overview" % (slug, p["id"]),
                       location=loc, grade=", ".join(x for x in kinds if x),
                       unit=" · ".join(dict.fromkeys(x for x in units if x)),
                       posted=iso_date(p.get("createdAt") or ""),
                       description=p.get("richtextDescription") or ""))
    return out


SR = "https://api.smartrecruiters.com/v1/companies/%s/postings"


def smartrecruiters(org: str, company: str) -> list:
    """SmartRecruiters public postings API (jobs.smartrecruiters.com/<company>). The list has no
    description: smartrecruiters_describe() reads it per posting."""
    out, offset = [], 0
    while True:
        r = session.get(SR % company, params={"limit": 100, "offset": offset}, timeout=TIMEOUT)
        r.raise_for_status()
        d = r.json()
        for p in d.get("content") or []:
            loc = p.get("location") or {}
            where = ", ".join(x for x in (loc.get("city"), (loc.get("country") or "").upper()) if x)
            if loc.get("remote"):
                where = (where + " (remote)").strip()
            out.append(job(org, p["id"], p.get("name", ""),
                           "https://jobs.smartrecruiters.com/%s/%s" % (company, p["id"]),
                           location=where, unit=(p.get("department") or {}).get("label", ""),
                           posted=iso_date(p.get("releasedDate") or "")))
        offset += 100
        if not d.get("content") or offset >= d.get("totalFound", 0):
            return out


def smartrecruiters_describe(company: str, j: dict) -> str:
    r = session.get(SR % company + "/" + j["id"].split(":", 1)[-1], timeout=TIMEOUT)  # id is "<org>:<id>"
    r.raise_for_status()
    sections = (r.json().get("jobAd") or {}).get("sections") or {}
    return "\n".join((s or {}).get("text") or "" for s in sections.values())


def bytedance_ats(org: str, host: str, site: str, url: str, lang: str = "en-US",
                  per_page: int = 100, portal_type: int = 2, headers: dict = None) -> list:
    """ByteDance's own hiring system, shared by jobs.bytedance.com and lifeattiktok.com and sold as
    Feishu Hire (飞书招聘, <tenant>.jobs.feishu.cn; there portal_type 6 and the portal-channel /
    portal-platform headers): POST /api/v1/search/job/posts after fetching a CSRF token (the
    site's own form token, as for SuccessFactors). `site` is the website-path header ("en" =
    ByteDance global, "society" = ByteDance China experienced hires, "tiktok" = TikTok, "index" =
    a Feishu tenant's main portal); url % id is the posting page.
    The list carries the full description and requirements; no closing date."""
    h = {"Content-Type": "application/json", "Referer": "https://%s/" % host, "Origin": "https://%s" % host,
         "website-path": site, "Accept-Language": lang}
    h.update(headers or {})
    r = session.post("https://%s/api/v1/csrf/token" % host, json={"portal_entrance": 1}, headers=h,
                     timeout=TIMEOUT)
    r.raise_for_status()
    h["x-csrf-token"] = ((r.json().get("data") or {}).get("token") or r.cookies.get("atsx-csrf-token")
                         or "")
    out, seen, offset, total = [], set(), 0, None
    while total is None or offset < total:
        body = {"keyword": "", "limit": per_page, "offset": offset, "job_category_id_list": [],
                "location_code_list": [], "subject_id_list": [], "recruitment_id_list": [],
                "portal_type": portal_type, "job_function_id_list": [], "portal_entrance": 1}
        r = session.post("https://%s/api/v1/search/job/posts" % host, json=body, headers=h, timeout=TIMEOUT)
        r.raise_for_status()
        d = r.json()
        if d.get("code") != 0:
            raise RuntimeError("%s: %s" % (host, d.get("message")))
        data = d.get("data") or {}
        total = data.get("count") or 0
        posts = data.get("job_post_list") or []
        if not posts:
            break
        for p in posts:
            if p["id"] in seen:
                continue
            seen.add(p["id"])
            name = lambda x: (x or {}).get("i18n_name") or (x or {}).get("en_name") or (x or {}).get("name") or ""
            cat = p.get("job_category") or {}
            unit = " · ".join(x for x in (name(cat.get("parent")), name(cat)) if x)
            rt = p.get("recruit_type") or {}
            cities = "; ".join(dict.fromkeys(name(c) for c in (p.get("city_list") or [p.get("city_info")]) if name(c)))
            ts = p.get("publish_time")
            out.append(job(org, p["id"], p.get("title", ""), url % p["id"],
                           location=cities, grade=name(rt), unit=unit,
                           posted=iso_date(datetime.fromtimestamp(ts / 1000, timezone.utc).isoformat()) if ts else "",
                           description="\n\n".join(x for x in (p.get("description"), p.get("requirement")) if x)))
        offset += len(posts)
    return out


# country codes in Scalis locations; roles.REGIONS reads names (a bare "IN" would be Indiana)
COUNTRIES = {"US": "United States", "CA": "Canada", "GB": "United Kingdom", "NO": "Norway",
             "DE": "Germany", "FR": "France", "NL": "Netherlands", "ES": "Spain", "IT": "Italy",
             "IN": "India", "SG": "Singapore", "MY": "Malaysia", "ID": "Indonesia",
             "TH": "Thailand", "JP": "Japan", "KR": "Korea", "CN": "China", "AU": "Australia",
             "AE": "UAE", "SA": "Saudi Arabia", "QA": "Qatar", "BR": "Brazil", "MX": "Mexico",
             "ZA": "South Africa"}
_RSC = re.compile(r'self\.__next_f\.push\(\[1,"((?:[^"\\]|\\.)*)"\]\)')


def scalis(org: str, host: str, limit: int = 50) -> list:
    """Scalis job board (<company>.scalis.ai/jobs): a server-rendered Next.js page whose React
    payload (self.__next_f.push chunks) holds the search results as JobSearchResultType objects.
    Paged with page/limit. The description there is a reference into the payload, so the job page
    is read for it (page_describe)."""
    out, seen, dec = [], set(), json.JSONDecoder()
    for page in range(1, 41):
        r = session.get("https://%s/jobs" % host, params={"page": page, "limit": limit},
                        timeout=TIMEOUT)
        r.raise_for_status()
        rsc = "".join(json.loads('"%s"' % c) for c in _RSC.findall(r.text))
        new = 0
        for m in re.finditer(r'\{"__typename":"JobSearchResultType"', rsc):
            o, _ = dec.raw_decode(rsc, m.start())
            if o.get("id") in seen:
                continue
            seen.add(o.get("id"))
            new += 1
            locs = ["%s, %s" % (l.get("city") or l.get("state") or "",
                                COUNTRIES.get(l.get("country") or "", l.get("country") or ""))
                    for l in o.get("locations") or []]
            loc = "; ".join(x.strip(", ") for x in locs if x.strip(", "))
            if o.get("workplace") == "REMOTE":
                loc += " (remote)"
            kind = (o.get("employment") or "").replace("_", "-").capitalize()
            desc = o.get("descriptionHtml") or o.get("description") or ""
            if desc.startswith("$"):  # a reference into the React payload ("$79"): the job page
                desc = ""             # is server-rendered, so the default page_describe reads it
            out.append(job(org, str(o["id"]), (o.get("title") or "").strip(), o.get("url") or "",
                           location=loc, grade=kind, unit=o.get("department") or "",
                           posted=iso_date(o.get("postedAt") or ""),
                           description=desc))
        if new < limit:
            return out
    return out
