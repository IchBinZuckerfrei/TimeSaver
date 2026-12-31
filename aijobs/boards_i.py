"""Adapters for university research centres (agent I): a centre's openings usually sit in the parent
university's HR system, which lists every unit's postings. Each helper searches the parent system
for the centre's name and keeps only postings whose title, unit or description names the centre
(`names`: regexes, matched case-sensitively unless written with (?i)).

- harvard(): Harvard's SmartRecruiters company (careers.harvard.edu is a front end over it). The list has
  the school (custom field "Brands") but no unit, so the postings of the centre's likely schools and any
  posting whose title / department matches are read in full (cached for the run).
- phenom(): Phenom People career site (UVA, jobs.virginia.edu): POST /widgets refineSearch with a keyword,
  then the posting page's ddo JSON for the description.
- oracle_search(): Oracle Recruiting Cloud keyword / organization finder (Stanford, Tulane).
- workday_search(): Workday CXS searchText (UW, Penn); descriptions from the posting JSON.
- silkroad(): SilkRoad OnDemand (Boston University) ?SearchString= (server-rendered).
- umich(): careers.umich.edu search (Drupal; the list shows the department).
- peopleadmin(): PeopleAdmin search (GWU, gwu.jobs).
"""
import json
import re
import threading
import time

from scraper.common import (WORKDAY_LOCK, get, html_text, iso_date, job, pmap, session, soup, text,
                            workday_describe)

TIMEOUT = 40


def named(names, *texts):
    blob = "\n".join(t or "" for t in texts)
    return any(re.search(n, blob) for n in names)


def _sleep_lock():
    return WORKDAY_LOCK


# ---------------------------------------------------------------- Harvard (SmartRecruiters)
SR = "https://api.smartrecruiters.com/v1/companies/HarvardUniversity/postings"
_harvard = {"list": None, "text": {}}
_hlock = threading.Lock()


def _harvard_list():
    with _hlock:
        if _harvard["list"] is None:
            out, off = [], 0
            while True:
                r = session.get(SR, params={"limit": 100, "offset": off}, timeout=TIMEOUT)
                r.raise_for_status()
                d = r.json()
                out += d.get("content") or []
                off += 100
                if not d.get("content") or off >= d.get("totalFound", 0):
                    break
            _harvard["list"] = out
        return _harvard["list"]


def _harvard_text(pid):
    with _hlock:
        if pid in _harvard["text"]:
            return _harvard["text"][pid]
    r = session.get(SR + "/" + pid, timeout=TIMEOUT)
    r.raise_for_status()
    secs = (r.json().get("jobAd") or {}).get("sections") or {}
    t = html_text("\n".join((s or {}).get("text") or "" for s in secs.values()))
    with _hlock:
        _harvard["text"][pid] = t
    return t


def _brand(p):
    return next((c.get("valueLabel", "") for c in p.get("customField") or []
                 if c.get("fieldLabel") == "Brands"), "")


def harvard(org, names, schools=("Graduate School of Education", "Kennedy School")):
    posts = _harvard_list()
    cand = [p for p in posts
            if any(s in _brand(p) for s in schools)
            or named(names, p.get("name"), (p.get("department") or {}).get("label"))]
    texts = pmap(lambda p: _harvard_text(p["id"]), cand, workers=4)
    out = []
    for p, t in zip(cand, texts):
        if not named(names, p.get("name"), (p.get("department") or {}).get("label"), t):
            continue
        loc = p.get("location") or {}
        out.append(job(org, p["id"], p.get("name", ""),
                       "https://jobs.smartrecruiters.com/HarvardUniversity/%s" % p["id"],
                       location=loc.get("fullLocation") or "", unit=_brand(p),
                       posted=iso_date(p.get("releasedDate") or ""), description=t))
    return out


# ---------------------------------------------------------------- Phenom (UVA)
def phenom_search(host, keyword, size=100):
    body = {"lang": "en_us", "deviceType": "desktop", "country": "us", "pageName": "search-results",
            "ddoKey": "refineSearch", "sortBy": "", "subsearch": "", "from": 0, "jobs": True,
            "counts": True, "all_fields": [], "pageType": "landingPage", "size": size,
            "clearAll": False, "jdsource": "facets", "isSliderEnable": False, "pageId": "page1",
            "siteType": "external", "keywords": keyword, "global": True, "selected_fields": {},
            "locationData": {}}
    r = session.post("https://%s/widgets" % host, json=body, timeout=TIMEOUT)
    r.raise_for_status()
    rs = r.json()["refineSearch"]
    return (rs.get("data") or {}).get("jobs") or []


def phenom_detail(host, job_id):
    r = get("https://%s/us/en/job/%s" % (host, job_id))
    t = r.text
    i = t.find("phApp.ddo")
    d, _ = json.JSONDecoder().raw_decode(t[t.find("{", i):])
    return d["jobDetail"]["data"]["job"]


def phenom(org, host, keywords, names):
    seen = {}
    for k in keywords:
        for j in phenom_search(host, k):
            seen[j["jobId"]] = j
    rows = list(seen.values())
    details = pmap(lambda j: phenom_detail(host, j["jobId"]), rows, workers=4)
    out = []
    for j, d in zip(rows, details):
        desc = html_text(d.get("description") or "")
        if not named(names, j.get("title"), desc):
            continue
        out.append(job(org, j["jobId"], j.get("title", ""),
                       "https://%s/us/en/job/%s" % (host, j["jobId"]),
                       location=j.get("cityStateCountry") or j.get("location") or "",
                       unit=j.get("company") or "", posted=iso_date(j.get("postedDate") or ""),
                       description=desc))
    return out


# ---------------------------------------------------------------- Oracle Recruiting Cloud
def oracle_search(org, host, site, keywords, names, organization_ids=(), url=None):
    """Postings found by keyword (a word search: any word) or in the given organizations, kept when
    the full description (Oracle's detail record) matches `names`."""
    api = "https://%s/hcmRestApi/resources/latest/" % host
    url = url or "https://%s/hcmUI/CandidateExperience/en/sites/%s/job/%%s" % (host, site)
    found = {}

    def run(extra):
        off = 0
        while True:
            r = session.get(api + "recruitingCEJobRequisitions", params={
                "onlyData": "true", "expand": "requisitionList.secondaryLocations",
                "finder": "findReqs;siteNumber=%s,%slimit=50,offset=%d" % (site, extra, off)},
                timeout=TIMEOUT)
            r.raise_for_status()
            it = (r.json().get("items") or [{}])[0]
            batch = it.get("requisitionList") or []
            for q in batch:
                found[str(q["Id"])] = q
            off += len(batch)
            if not batch or off >= (it.get("TotalJobsCount") or 0):
                return

    for k in keywords:
        run('keyword="%s",' % k)
    for oid in organization_ids:
        run("selectedOrganizationsFacet=%s," % oid)

    def detail(q):
        r = session.get(api + "recruitingCEJobRequisitionDetails", params={
            "onlyData": "true", "finder": 'ById;Id="%s",siteNumber=%s' % (q["Id"], site)},
            timeout=TIMEOUT)
        r.raise_for_status()
        return (r.json().get("items") or [{}])[0]

    rows = list(found.values())
    out = []
    for q, d in zip(rows, pmap(detail, rows, workers=4)):
        desc = html_text("\n".join(d.get(k) or "" for k in (
            "ExternalDescriptionStr", "ExternalResponsibilitiesStr", "ExternalQualificationsStr")))
        unit = d.get("Department") or d.get("Organization") or ""
        if not named(names, q.get("Title"), unit, desc):
            continue
        rid = str(q["Id"])
        out.append(job(org, rid, q.get("Title", ""), url % rid, location=q.get("PrimaryLocation") or "",
                       unit=unit, posted=iso_date(q.get("PostedDate") or ""),
                       deadline=iso_date(d.get("ExternalPostedEndDate") or ""), description=desc))
    return out


def oracle_org_ids(host, site, keyword, name_regex):
    """Ids of the organizations (facet) among a keyword search's results whose name matches."""
    r = session.get("https://%s/hcmRestApi/resources/latest/recruitingCEJobRequisitions" % host, params={
        "onlyData": "true",
        "finder": 'findReqs;siteNumber=%s,keyword="%s",facetsList=ORGANIZATIONS,limit=1,offset=0'
                  % (site, keyword)}, timeout=TIMEOUT)
    r.raise_for_status()
    it = (r.json().get("items") or [{}])[0]
    return [o["Id"] for o in it.get("organizationsFacet") or [] if re.search(name_regex, o["Name"])]


# ---------------------------------------------------------------- Workday (searchText)
def myworkday_describe(j):
    """Posting JSON of a myworkdaysite.com posting: https://<host>/en-US/recruiting/<tenant>/<site>/job/..."""
    m = re.match(r"https://([^/]+)/(?:[a-z]{2}-[A-Z]{2}/)?recruiting/([^/]+)/([^/]+)(/job/.+)", j["url"])
    if not m:
        return ""
    host, tenant, site, path = m.groups()
    with WORKDAY_LOCK:
        time.sleep(1.5)
        r = session.get("https://%s/wday/cxs/%s/%s%s" % (host, tenant, site, path), timeout=TIMEOUT)
    r.raise_for_status()
    return html_text((r.json().get("jobPostingInfo") or {}).get("jobDescription", ""))



def workday_search(org, host, tenant, site, terms, names):
    """Workday CXS jobs search per term (a word search), then the posting JSON of every hit is read
    and kept when it names the centre."""
    api = "https://%s/wday/cxs/%s/%s/jobs" % (host, tenant, site)
    base = "https://%s/en-US/recruiting/%s/%s" % (host, tenant, site)
    hits = {}
    for term in terms:
        off = 0
        while off < 400:
            with WORKDAY_LOCK:
                time.sleep(1.5)
                r = session.post(api, json={"limit": 20, "offset": off, "searchText": term,
                                            "appliedFacets": {}}, timeout=TIMEOUT)
            r.raise_for_status()
            d = r.json()
            ps = d.get("jobPostings") or []
            for p in ps:
                hits[p["externalPath"]] = p
            off += len(ps)
            if not ps or off >= d.get("total", 0):
                break
    out = []
    for path, p in hits.items():
        j = job(org, (p.get("bulletFields") or [path])[0], p.get("title", ""), base + path,
                location=p.get("locationsText", ""))
        desc = myworkday_describe(j)
        if named(names, p.get("title"), desc):
            j["description"] = desc
            out.append(j)
    return out


# ---------------------------------------------------------------- SilkRoad (Boston University)
def silkroad(org, base, keywords, names):
    """base = https://jobs.silkroad.com/BU/External ; the list's search is a word search."""
    hits = {}
    for k in keywords:
        page = 1
        while True:
            r = get(base, params={"SearchString": k, "page": page} if page > 1 else {"SearchString": k})
            s = soup(r.text)
            rows = s.select("a.sr-panel")
            if not s.select_one("#Jobs_PagedJobList_CurrentPageText") and not rows and page == 1 \
                    and "Jobs_PagedJobList" not in r.text and "no jobs" not in r.text.lower():
                pass  # zero results renders no list at all
            for a in rows:
                hits[a["href"]] = a
            m = re.search(r"Page (\d+) of (\d+)", s.get_text(" "))
            if not m or int(m.group(1)) >= int(m.group(2)):
                break
            page += 1
    out = []
    for href, a in hits.items():
        url = "https://jobs.silkroad.com" + href
        s = soup(get(url).text)
        t = text(s.select_one("#mainContent") or s)
        title = text(a.select_one(".sr-panel__title"))
        if not named(names, title, t):
            continue
        posted = re.search(r"Posted Date\s+(\d{1,2}/\d{1,2}/\d{4})", t)
        out.append(job(org, href.rsplit("/", 1)[-1], title, url,
                       location=text(a.select_one(".sr-panel__location")),
                       posted=iso_date(posted.group(1)) if posted else "", description=t))
    return out


def silkroad_describe(j):
    s = soup(get(j["url"]).text)
    return text(s.select_one("#mainContent") or s)


# ---------------------------------------------------------------- University of Michigan careers
def umich(org, keywords, names):
    base = "https://careers.umich.edu/search-jobs"
    rows = {}
    for k in keywords:
        page = 0
        while True:
            r = get(base, params={"keyword": k, "page": page})
            s = soup(r.text)
            trs = s.select("table tbody tr")
            if not trs and "no posted jobs" not in r.text:
                raise RuntimeError("careers.umich.edu search layout changed")
            for tr in trs:
                a = tr.select_one("td.views-field-title a")
                if a:
                    rows[a["href"]] = tr
            if len(trs) < 20 or not s.select_one("li.pager__item--next, a[rel=next]"):
                break
            page += 1
    out = []
    for href, tr in rows.items():
        title = text(tr.select_one("td.views-field-title"))
        dept = text(tr.select_one("td.views-field-field-job-department"))
        url = "https://careers.umich.edu" + href
        t = text(soup(get(url).text).select_one("main, #main-content") or soup(get(url).text))
        if not named(names, title, dept, t):
            continue
        out.append(job(org, text(tr.select_one("td.views-field-field-job-opening-id")), title, url,
                       location=text(tr.select_one("td.views-field-field-job-work-location")),
                       unit=dept, posted=iso_date(text(tr.select_one("time"))), description=t))
    return out


# ---------------------------------------------------------------- PeopleAdmin (GWU)
def peopleadmin(org, host, keywords, names):
    hits = {}
    for k in keywords:
        r = get("https://%s/postings/search" % host, params={"query": k, "commit": "Search"})
        s = soup(r.text)
        if not s.select_one("form[action*='/postings/search'], #search_form, form"):
            raise RuntimeError("%s search layout changed" % host)
        for a in s.select("div.job-title a[href*='/postings/']"):
            hits[a["href"]] = text(a)
    out = []
    for href, title in hits.items():
        url = "https://%s%s" % (host, href)
        t = text(soup(get(url).text).select_one("#main-content, main, body"))
        if named(names, title, t):
            out.append(job(org, href.rsplit("/", 1)[-1], title, url, description=t))
    return out


def smartrecruiters_describe(j):
    """describe() for the Harvard modules: the posting's text."""
    return _harvard_text(j["id"].split(":", 1)[-1])
