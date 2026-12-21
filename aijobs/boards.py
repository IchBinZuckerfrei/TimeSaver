"""Ashby with pay ranges. scraper/boards.ashby() doesn't request compensation and
scraper.common.job() has no pay field, so OpenAI's board is read here; the rest of the posting
is built the same way. Also SmartRecruiters and ByteDance's own hiring system (jobs.bytedance.com,
lifeattiktok.com)."""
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
                  per_page: int = 100) -> list:
    """ByteDance's own hiring system, shared by jobs.bytedance.com and lifeattiktok.com:
    POST /api/v1/search/job/posts after fetching a CSRF token (the site's own form token, as for
    SuccessFactors). `site` is the website-path header ("en" = ByteDance global, "society" =
    ByteDance China experienced hires, "tiktok" = TikTok); url % id is the posting page.
    The list carries the full description and requirements; no closing date."""
    h = {"Content-Type": "application/json", "Referer": "https://%s/" % host, "Origin": "https://%s" % host,
         "website-path": site, "Accept-Language": lang}
    r = session.post("https://%s/api/v1/csrf/token" % host, json={"portal_entrance": 1}, headers=h,
                     timeout=TIMEOUT)
    r.raise_for_status()
    h["x-csrf-token"] = (r.json().get("data") or {}).get("token") or ""
    out, seen, offset, total = [], set(), 0, None
    while total is None or offset < total:
        body = {"keyword": "", "limit": per_page, "offset": offset, "job_category_id_list": [],
                "location_code_list": [], "subject_id_list": [], "recruitment_id_list": [],
                "portal_type": 2, "job_function_id_list": [], "portal_entrance": 1}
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
