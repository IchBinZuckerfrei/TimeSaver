"""Shared helpers for source modules.

Every module in scraper/sources/ exposes:
    ORG  = "IMF"               # display name
    def fetch() -> list[dict]  # list of job() dicts; raise on failure

Keep code Python 3.9 compatible (no match statements, no `X | Y` types).
"""
import io
import json
import re
import threading
import time
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timedelta, timezone
from urllib.parse import urlparse
from zoneinfo import ZoneInfo

import requests
import urllib3
from bs4 import BeautifulSoup

TIMEOUT = 40
session = requests.Session()
session.headers.update({
    "User-Agent": "Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 (KHTML, like Gecko) "
                  "Chrome/124.0 Safari/537.36 job-tracker/1.0",
    "Accept": "application/json, text/html;q=0.9, */*;q=0.8",
    "Accept-Language": "en-US,en;q=0.9",
})


class Later(Exception):
    """Raised by a describe() when the site refuses for now (a WAF's rate limit): details.py leaves
    the posting for the next run without counting a try, so it isn't given up as "no description"."""


# A Cloudflare challenge (header cf-mitigated: challenge; Workday serves it with HTTP 429 and no
# Retry-After) is not retried: it doesn't clear within a run's backoff, and asking again only keeps the
# client flagged. The host is then left alone for CHALLENGE_REST: later requests to it raise Challenged
# at once, so a fetch() fails (the source keeps its last postings) and a describe() leaves the posting
# for the next run without counting a try. Other hosts carry on (on 2026-12-27 UNHCR's and WEF's Workday
# tenants were challenged from their first request while WFP, WRI and WTO answered).
# Workday requests also go out WORKDAY_GAP seconds apart, across all tenants: plain politeness.
CHALLENGE_REST = 15 * 60
WORKDAY_HOSTS = (".myworkdayjobs.com", ".myworkdaysite.com")
WORKDAY_GAP = 1.5
_clock = threading.Lock()
_state = {"workday_next": 0.0, "challenged": {}}  # host -> monotonic time it may be asked again


class Challenged(requests.exceptions.RetryError, Later):
    """The host answered with a bot challenge (see CHALLENGE_REST)."""


def challenged(r) -> bool:
    return (r.headers.get("cf-mitigated") or "").lower() == "challenge"


class _Retry(requests.adapters.Retry):
    def increment(self, method=None, url=None, response=None, error=None, _pool=None, _stacktrace=None):
        if response is not None and challenged(response):
            raise urllib3.exceptions.MaxRetryError(
                _pool, url, urllib3.exceptions.ResponseError("Cloudflare challenge (HTTP %d)" % response.status))
        return super().increment(method, url, response, error, _pool, _stacktrace)


class _Adapter(requests.adapters.HTTPAdapter):
    def send(self, request, **kwargs):
        host = urlparse(request.url).hostname or ""
        with _clock:
            now = time.monotonic()
            if now < _state["challenged"].get(host, 0):
                raise Challenged("%s answered with a Cloudflare challenge; not asking again for %d min"
                                 % (host, (_state["challenged"][host] - now) // 60 + 1), request=request)
            if host.endswith(WORKDAY_HOSTS):
                if now < _state["workday_next"]:
                    time.sleep(_state["workday_next"] - now)
                _state["workday_next"] = time.monotonic() + WORKDAY_GAP
        try:
            return super().send(request, **kwargs)
        except requests.exceptions.RetryError as e:
            if "Cloudflare challenge" not in str(e):
                raise
            with _clock:
                _state["challenged"][host] = time.monotonic() + CHALLENGE_REST
            print("%s answered with a Cloudflare challenge; leaving it for %d min" % (host, CHALLENGE_REST // 60))
            raise Challenged(str(e), request=request) from e


adapter = _Adapter(pool_connections=32, pool_maxsize=32, max_retries=_Retry(
    total=4, backoff_factor=3, status_forcelist=(429, 500, 502, 503, 504), allowed_methods=None))
session.mount("https://", adapter)
session.mount("http://", adapter)


def job(org: str, id: str, title: str, url: str,
        location: str = "", grade: str = "", posted: str = "",
        deadline: str = "", unit: str = "", deadline_at: str = "", description: str = "",
        duration: str = "") -> dict:
    """posted / deadline: ISO date 'YYYY-MM-DD' when known, else ''.
    deadline_at: exact closing instant as ISO 8601 with offset (see instant() / local_instant()),
    only when the source states a time (or a fixed documented time); deadline is then its local date.
    description: full job description (text or HTML) when the source returns it anyway; it feeds
    scraper/details.py and is not written to jobs.json. Otherwise a module may define describe(job).
    duration: contract length in Chinese (duration_zh()) when the source lists it; only set when known,
    else details.py reads it from the description."""
    d = {
        "id": f"{org}:{id}",
        "org": org,
        "title": " ".join((title or "").split()),
        "url": url,
        "location": " ".join((location or "").split()),
        "grade": " ".join((grade or "").split()),
        "unit": " ".join((unit or "").split()),
        "posted": posted,
        "deadline": deadline,
        "deadline_at": deadline_at,
    }
    if duration:
        d["duration"] = duration
    if description:
        d["description"] = description
    return d


def impossible_deadline(j: dict) -> None:
    """A deadline before the posting date is the org's slip (UNESCO's Dakar consultants, posted 2026-12-08
    with "Application deadline … 30/08/2026" and still listed): shown as no deadline, the stated date kept in
    deadline_typo for the site's tooltip (user's wish of 2026-12-31). Used by both tabs' run.py before the
    closed check and at the end of details.merge(), which would otherwise fill the same date back in from
    the JD."""
    posted = (j.get("posted") or "")[:10]
    if j.get("deadline") and re.match(r"\d{4}-\d\d-\d\d$", posted) and j["deadline"] < posted:
        j.update(deadline_typo=j["deadline"], deadline="", deadline_at="", deadline_assumed=False)


def duration_zh(text: str) -> str:
    """A listed contract length -> Chinese: '12 MONTHS' -> '12 个月', '2 years' -> '2 年';
    other wording is kept as it is, '' / '0' -> ''."""
    t = " ".join((text or "").split())
    m = re.fullmatch(r"(\d+(?:\.\d+)?)\s*(months?|years?|weeks?|days?)", t, re.I)
    if not m:
        return "" if t in ("", "0") else t
    if float(m.group(1)) == 0:
        return ""
    return m.group(1) + " " + {"m": "个月", "y": "年", "w": "周", "d": "天"}[m.group(2)[0].lower()]


def html_text(html: str) -> str:
    """Job description HTML -> plain text with line breaks."""
    s = soup(html or "")
    for t in s(["script", "style", "noscript", "nav", "header", "footer", "form"]):
        t.decompose()
    lines = (" ".join(x.split()) for x in s.get_text("\n").splitlines())
    return "\n".join(x for x in lines if x)


def page_describe(job: dict) -> str:
    """Default describe(): the posting page's visible text (fine for server-rendered pages)."""
    return html_text(get(job["url"]).text)


def pdf_text(url: str) -> str:
    """Text of a PDF job description (some boards publish only that); '' if it isn't a readable PDF."""
    try:
        from pypdf import PdfReader
    except ImportError:  # requirements.txt lists pypdf; without it PDF-only postings get no summary
        return ""
    import logging
    logging.getLogger("pypdf").setLevel(logging.ERROR)  # malformed-but-readable PDFs warn a lot
    data = get(url).content
    if not data.startswith(b"%PDF"):
        return ""
    return "\n".join(p.extract_text() or "" for p in PdfReader(io.BytesIO(data)).pages)


def workday_describe(job: dict) -> str:
    """Workday posting JSON for a URL like https://<host>/en-US/<site>/job/... ."""
    m = re.match(r"https://([^/]+)/(?:[a-z]{2}-[A-Z]{2}/)?([^/]+)(/job/.+)", job["url"])
    if not m:
        return ""
    host, site, path = m.groups()
    tenant = host.split(".")[0]
    with WORKDAY_LOCK:
        time.sleep(1)  # same rate limits as the list crawl
        r = session.get(f"https://{host}/wday/cxs/{tenant}/{site}{path}", timeout=TIMEOUT)
    r.raise_for_status()
    return html_text((r.json().get("jobPostingInfo") or {}).get("jobDescription", ""))


def instant(text: str) -> str:
    """ISO timestamp with Z/offset (e.g. '2027-01-10T04:59:59.000Z') -> normalized
    'YYYY-MM-DDTHH:MM:SS+00:00'; '' if it has no time or offset."""
    if not text:
        return ""
    t = str(text).strip().replace("Z", "+00:00")
    t = re.sub(r"\.\d+(?=[+-]\d{2}:?\d{2}$)", "", t)
    try:
        dt = datetime.fromisoformat(t)
    except ValueError:
        return ""
    return dt.isoformat(timespec="seconds") if dt.tzinfo else ""


def local_instant(date: str, hhmm: str, tz: str) -> str:
    """'2026-12-25', '23:59', 'Europe/Zurich' -> '2026-12-25T23:59:00+01:00'."""
    if not date:
        return ""
    try:
        dt = datetime.strptime(f"{date} {hhmm}", "%Y-%m-%d %H:%M").replace(tzinfo=ZoneInfo(tz))
    except (ValueError, KeyError):
        return ""
    return dt.isoformat(timespec="seconds")


def local_date(at: str, tz: str) -> str:
    """Instant -> calendar date in the organization's time zone."""
    try:
        return datetime.fromisoformat(at).astimezone(ZoneInfo(tz)).strftime("%Y-%m-%d")
    except (ValueError, TypeError, KeyError):
        return ""


def _hhmm(text: str) -> str:
    """'11:59 p.m.' / '23:59' / '11:59PM' -> '23:59'; '' if no time."""
    m = re.search(r"(\d{1,2}):(\d{2})(?::\d{2})?\s*([ap])?\.?\s*m?\.?", text or "", re.I)
    if not m:
        return ""
    h = int(m.group(1)) % 12 if m.group(3) else int(m.group(1))
    if (m.group(3) or "").lower() == "p":
        h += 12
    return f"{h:02d}:{m.group(2)}"


MDY = ("%m/%d/%Y", "%d/%m/%Y")
DMY = ("%d/%m/%Y", "%m/%d/%Y")
OTHER = ("%Y-%m-%d", "%d %b %Y", "%d %B %Y", "%b %d, %Y", "%B %d, %Y", "%d-%b-%Y",
         "%d/%b/%Y", "%d-%B-%Y", "%d.%m.%Y")


def iso_date(text: str, dayfirst: bool = False, formats=None) -> str:
    """Best-effort parse of a date string to YYYY-MM-DD; '' if it fails.
    Slash dates are month-first unless dayfirst=True. Trailing times are ignored."""
    if not text:
        return ""
    text = " ".join(str(text).split())
    m = re.match(r"\d{4}-\d{2}-\d{2}", text)
    if m:
        return m.group(0)
    text = re.sub(r",?\s*(at\s+)?\d{1,2}:\d{2}.*$", "", text).strip(" ,")
    for fmt in formats or ((DMY if dayfirst else MDY) + OTHER):
        try:
            return datetime.strptime(text, fmt).strftime("%Y-%m-%d")
        except ValueError:
            pass
    return ""


def soup(html: str) -> BeautifulSoup:
    return BeautifulSoup(html, "lxml")


def text(el) -> str:
    return el.get_text(" ", strip=True) if el is not None else ""


def get(url, **kw):
    r = session.get(url, timeout=TIMEOUT, **kw)
    r.raise_for_status()
    return r


def pmap(fn, items, workers=8):
    with ThreadPoolExecutor(max_workers=workers) as pool:
        return list(pool.map(fn, items))


def _posted_ago(s: str) -> str:
    """Workday 'Posted Today' / 'Posted 3 Days Ago' -> ISO date."""
    s = (s or "").lower()
    today = datetime.now(timezone.utc).date()
    if "today" in s:
        return today.isoformat()
    if "yesterday" in s:
        return (today - timedelta(days=1)).isoformat()
    m = re.search(r"(\d+)\+?\s+days?", s)
    if m and "+" not in s:
        return (today - timedelta(days=int(m.group(1)))).isoformat()
    return ""


# "Closing based on :<location>( Time zone )" -> IANA zone
WORKDAY_TZ = {"Washington DC": "America/New_York", "New York": "America/New_York",
              "Geneva": "Europe/Zurich", "Ghana": "Africa/Accra", "Tokyo": "Asia/Tokyo",
              "Brussels": "Europe/Brussels", "Paris": "Europe/Paris"}
WORKDAY_LOCK = threading.Lock()  # shared by every Workday source


def workday(org: str, host: str, tenant: str, site: str,
            page_size: int = 20, max_jobs: int = 2000, delay: float = 2.0) -> list:
    """Public Workday CXS job search, e.g. imf.wd5.myworkdayjobs.com / imf / IMF.
    Workday tenants share rate limits, so crawl one tenant at a time."""
    with WORKDAY_LOCK:
        return _workday(org, host, tenant, site, page_size, max_jobs, delay)


def _workday(org, host, tenant, site, page_size, max_jobs, delay):
    api = f"https://{host}/wday/cxs/{tenant}/{site}/jobs"
    out, offset, total = [], 0, None
    while total is None or offset < min(total, max_jobs):
        if offset:
            time.sleep(delay)  # Workday rate-limits bursts with HTTP 429
        r = session.post(api, json={"limit": page_size, "offset": offset,
                                    "searchText": "", "appliedFacets": {}},
                         timeout=TIMEOUT)
        r.raise_for_status()
        data = r.json()
        if total is None:
            total = data.get("total", 0)
        postings = data.get("jobPostings", [])
        if not postings:
            break
        for p in postings:
            path = p.get("externalPath", "")
            bullets = p.get("bulletFields") or []
            deadline = deadline_at = ""
            for b in bullets:
                m = re.search(r"(\d{1,2}/\d{1,2}/\d{4}|\d{4}-\d{2}-\d{2})", b)
                if m and ("apply" in b.lower() or "deadline" in b.lower() or "clos" in b.lower()):
                    deadline = iso_date(m.group(1))
                    tz = next((z for k, z in WORKDAY_TZ.items() if k in b), "")
                    hhmm = _hhmm(b[m.end():])
                    if tz and hhmm:
                        deadline_at = local_instant(deadline, hhmm, tz)
            out.append(job(org, bullets[0] if bullets else path, p.get("title", ""),
                           f"https://{host}/en-US/{site}{path}",
                           location=p.get("locationsText", ""),
                           posted=_posted_ago(p.get("postedOn", "")), deadline=deadline,
                           deadline_at=deadline_at))
        offset += len(postings)
    return out


def oracle(org: str, host: str, site: str, job_url: str = "", details: bool = True) -> list:
    """Oracle Recruiting Cloud candidate-experience REST API (UNDP/UNFPA/UN Women/WMO share
    estm.fa.em2.oraclecloud.com; IOM, GCF have their own pods). Details add contract type,
    grade, department and closing date (one request per posting, run in parallel)."""
    api = f"https://{host}/hcmRestApi/resources/latest/"
    job_url = job_url or f"https://{host}/hcmUI/CandidateExperience/en/sites/{site}/job/%s"
    reqs, offset, total = [], 0, None
    while total is None or offset < total:
        r = session.get(api + "recruitingCEJobRequisitions", params={
            "onlyData": "true", "expand": "requisitionList.secondaryLocations",
            "finder": "findReqs;siteNumber=%s,limit=25,offset=%d,sortBy=POSTING_DATES_DESC"
                      % (site, offset)}, timeout=TIMEOUT)
        r.raise_for_status()
        item = (r.json().get("items") or [{}])[0]
        total = item.get("TotalJobsCount") or 0
        batch = item.get("requisitionList") or []
        if not batch:
            break
        reqs += batch
        offset += len(batch)

    def detail(q):
        if not details:
            return {}
        try:
            d = session.get(api + "recruitingCEJobRequisitionDetails", params={
                "onlyData": "true",
                "finder": 'ById;Id="%s",siteNumber=%s' % (q["Id"], site)}, timeout=TIMEOUT)
            d.raise_for_status()
            return (d.json().get("items") or [{}])[0]
        except Exception:
            return {}  # details are optional

    out = []
    for q, det in zip(reqs, pmap(detail, reqs)):
        rid = str(q["Id"])
        grade = " · ".join(x for x in (det.get("JobGrade"), det.get("RequisitionType")) if x)
        out.append(job(org, rid, q.get("Title", ""), job_url % rid,
                       location=q.get("PrimaryLocation") or "",
                       grade=grade, unit=det.get("Department") or det.get("Organization") or "",
                       posted=iso_date(q.get("PostedDate") or ""),
                       deadline=iso_date(det.get("ExternalPostedEndDate") or "")
                       or iso_date(q.get("PostingEndDate") or ""),
                       deadline_at=instant(det.get("ExternalPostedEndDate") or ""),
                       description="\n".join(det.get(k) or "" for k in (
                           "ExternalDescriptionStr", "ExternalResponsibilitiesStr",
                           "ExternalQualificationsStr"))))
    return out


TALEO_BODY = {
    "multilineEnabled": False,
    "sortingSelection": {"sortBySelectionParam": "3", "ascendingSortingOrder": "false"},
    "fieldData": {"fields": {"KEYWORD": "", "LOCATION": "", "ORGANIZATION": ""}, "valid": True},
    "filterSelectionParam": {"searchFilterSelections": [
        {"id": "POSTING_DATE", "selectedValues": []}, {"id": "LOCATION", "selectedValues": []},
        {"id": "JOB_FIELD", "selectedValues": []}]},
    "advancedSearchFiltersSelectionParam": {"searchFilterSelections": [
        {"id": "ORGANIZATION", "selectedValues": []}, {"id": "LOCATION", "selectedValues": []},
        {"id": "JOB_FIELD", "selectedValues": []}]},
}


def taleo(org: str, host: str, section: str, portal: str, columns, dayfirst=False) -> list:
    """Oracle Taleo career section job board REST search.
    columns: names for the list columns, e.g. ("title", "location", "deadline")."""
    url = f"https://{host}/careersection/rest/jobboard/searchjobs?lang=en&portal={portal}"
    headers = {"tz": "GMT+00:00", "tzname": "UTC", "X-Requested-With": "XMLHttpRequest",
               "Content-Type": "application/json",
               "Referer": f"https://{host}/careersection/{section}/jobsearch.ftl?lang=en"}
    out, page = [], 1
    while True:
        body = dict(TALEO_BODY, pageNo=page)
        r = session.post(url, data=json.dumps(body), headers=headers, timeout=TIMEOUT)
        r.raise_for_status()
        data = r.json()
        rows = data.get("requisitionList") or []
        for q in rows:
            f = dict(zip(columns, q.get("column") or []))
            loc = f.get("location", "")
            if loc.startswith("["):
                try:
                    loc = ", ".join(json.loads(loc))
                except ValueError:
                    pass
            out.append(job(org, q.get("contestNo") or q["jobId"], f.get("title", ""),
                           f"https://{host}/careersection/{section}/jobdetail.ftl?job="
                           f"{q.get('contestNo') or q['jobId']}&lang=en",
                           location=loc, grade=f.get("grade", ""),
                           posted=iso_date(f.get("posted", ""), dayfirst),
                           deadline=iso_date(f.get("deadline", ""), dayfirst)))
        paging = data.get("pagingData") or {}
        if not rows or page * (paging.get("pageSize") or 25) >= (paging.get("totalCount") or 0):
            break
        page += 1
    return out


def successfactors(org: str, base: str, dayfirst: bool = False, default_grade: str = "",
                   id_prefix: str = "") -> list:
    """SAP SuccessFactors (jobs2web) career site, classic /search/ results table.
    Column meanings differ per site, so they are mapped from the header labels."""
    out, seen, start = [], set(), 0
    while True:
        r = get(base + "/search/", params={"q": "", "startrow": start, "locale": "en_US"})
        s = soup(r.text)
        labels = {}
        for th in s.select("th[id^=hdr]"):
            labels["col" + th["id"][3:]] = text(th).lower()
        rows = s.select("tr.data-row")
        new = 0
        for tr in rows:
            a = tr.select_one("a.jobTitle-link[href]")
            if not a:
                continue
            m = re.search(r"/(\d+)/?$", a["href"])
            jid = id_prefix + (m.group(1) if m else a["href"])
            if jid in seen:
                continue
            seen.add(jid)
            new += 1
            f = {"location": "", "grade": "", "posted": "", "deadline": "", "unit": []}
            for td in tr.select("td"):
                cls = next((c for c in td.get("class", []) if c in labels), None)
                if not cls or cls in ("colTitle",):
                    continue
                label, val = labels[cls], text(td)
                if "location" in label:
                    f["location"] = val
                elif "clos" in label or "deadline" in label:
                    f["deadline"] = iso_date(val, dayfirst)
                elif "grade" in label:
                    f["grade"] = val
                elif "date" in label or "posted" in label:
                    f["posted"] = iso_date(val, dayfirst)
                elif val:
                    f["unit"].append(val)
            out.append(job(org, jid, text(a), base + a["href"], location=f["location"],
                           grade=f["grade"] or default_grade, unit=" · ".join(f["unit"]),
                           posted=f["posted"], deadline=f["deadline"]))
        total_m = re.search(r"Results\s*<b>[^<]*</b>\s*of\s*<b>(\d+)</b>", r.text)
        total = int(total_m.group(1)) if total_m else 0
        start += len(rows)
        if not rows or not new or start >= total:
            break
    return out


def successfactors_unify(org: str, base: str, locale: str = "en_GB") -> list:
    """Newer SuccessFactors 'Unify' career sites that load results via JSON (e.g. IDB, AIIB).
    Pages are only stable when sorted (sortBy "" overlaps and skips jobs), so sort by date and
    dedupe. Dates follow the locale: en_US gives M/D/YY, en_GB D/M/YYYY."""
    us = locale == "en_US"
    fmts = ("%m/%d/%y", "%m/%d/%Y") if us else ("%d/%m/%Y", "%d/%m/%y")

    def date(text):
        return iso_date(text, formats=fmts) if text else ""
    page = get(base + "/search/", params={"q": "", "locale": locale}).text
    tok = re.search(r'CSRFToken\s*=\s*"([^"]+)"', page)
    headers = {"X-CSRF-Token": tok.group(1) if tok else "", "Content-Type": "application/json"}
    out, seen, n, total = [], set(), 0, None
    while total is None or len(seen) < total:
        body = {"locale": locale, "pageNumber": n, "sortBy": "date", "keywords": "", "location": "",
                "facetFilters": {}, "brand": "", "skills": [], "categoryId": 0,
                "alertId": "", "rcmCandidateId": ""}
        r = session.post(base + "/services/recruiting/v1/jobs", data=json.dumps(body),
                         headers=headers, timeout=TIMEOUT)
        r.raise_for_status()
        d = r.json()
        total = d.get("totalJobs") or 0
        res = d.get("jobSearchResult") or []
        if not res or all((x.get("response") or {}).get("id") in seen for x in res):
            break
        for x in res:
            j = x.get("response") or {}
            if j.get("id") in seen:
                continue
            seen.add(j.get("id"))
            grade = " · ".join(v[0] for v in (j.get("filter4"), j.get("filter3")) if v)
            out.append(job(org, j["id"], j.get("unifiedStandardTitle", ""),
                           "%s/job/%s/%s-%s/" % (base, j.get("urlTitle", "job"), j["id"], locale),
                           location=", ".join(s.strip() for s in j.get("jobLocationShort") or []),
                           grade=grade, unit=", ".join(j.get("filter6") or []),
                           posted=date(j.get("unifiedStandardStart", "")),
                           deadline=date(j.get("unifiedStandardEnd", ""))))
        n += 1
    return out


def _workable_location(j):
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


def workable(org: str, account: str) -> list:
    """Workable public widget API: every published job in one response, with the full
    description HTML (details=true). A job with several locations comes once per location, so
    rows are merged by shortcode. Workable exposes no closing date."""
    r = session.get("https://apply.workable.com/api/v1/widget/accounts/" + account,
                    params={"details": "true"}, timeout=TIMEOUT)
    r.raise_for_status()
    rows = {}
    for j in r.json().get("jobs", []):
        k = j["shortcode"]
        if k in rows:
            rows[k]["locations"] = (rows[k].get("locations") or [
                {"city": rows[k].get("city"), "country": rows[k].get("country")}]) + (
                j.get("locations") or [{"city": j.get("city"), "country": j.get("country")}])
        else:
            rows[k] = dict(j)
    out = []
    for j in rows.values():
        grade = " · ".join(x for x in (j.get("experience"), j.get("employment_type")) if x)
        out.append(job(org, j["shortcode"], j.get("title", ""),
                       j.get("url") or "https://apply.workable.com/%s/j/%s/" % (account, j["shortcode"]),
                       location=_workable_location(j), grade=grade, unit=j.get("department") or "",
                       posted=iso_date(j.get("published_on") or j.get("created_at") or ""),
                       description=j.get("description") or ""))
    return out


# ---- UN Secretariat (careers.un.org): one API call shared by several entities ----
_un_lock = threading.Lock()
_un_cache = {}
UN_DEPT_ORG = {
    "United Nations Environment Programme": "UNEP",
    "United Nations Human Settlements Programme": "UN-Habitat",
    "United Nations Framework Convention on Climate Change": "UNFCCC",
    "United Nations Institute for Training and Research": "UNITAR",
    "United Nations University": "UNU",
    "International Civil Aviation Organization": "ICAO",
    "Universal Postal Union(UPU)": "UPU",
    "UPU - Legal Affairs Directorate": "UPU",
    "International Trade Centre": "ITC",
    "United Nations Relief and Works Agency (UNRWA)": "UNRWA",
    "United Nations Interregional Crime and Justice Research Institute": "UNICRI",
    "United Nations Institute for Disarmament Research": "UNIDIR",
}


def un_careers_all() -> list:
    """All job openings on careers.un.org as raw dicts (cached for the run)."""
    with _un_lock:
        if "list" not in _un_cache:
            items, page = [], 0
            while True:
                r = session.post("https://careers.un.org/api/public/opening/jo/list/filteredV2/en",
                                 json={"filterConfig": {"keyword": ""},
                                       "pagination": {"page": page, "itemPerPage": 100,
                                                      "sortBy": "startDate", "sortDirection": -1}},
                                 timeout=TIMEOUT)
                r.raise_for_status()
                d = r.json()["data"]
                items += d["list"]
                page += 1
                if not d["list"] or len(items) >= d["count"]:
                    break
            _un_cache["list"] = items
        return _un_cache["list"]


def _un_deadline(s: str) -> str:
    # endDate is end-of-day New York time expressed in UTC (e.g. ...T04:59:59Z)
    return local_date(instant(s), "America/New_York") or iso_date(s or "")


def un_describe(job: dict) -> str:
    """Full job opening text; the list API truncates jobDescription at ~6,000 characters."""
    jid = job["id"].split(":")[-1]
    r = get(f"https://careers.un.org/api/public/opening/joV2/{jid}/en")
    d = r.json()
    return (d.get("data", d) or {}).get("jobDescription") or ""


def un_careers_jobs(org: str, want) -> list:
    """Jobs from careers.un.org whose department maps to `org` (want(dept_org) -> bool)."""
    out = []
    for j in un_careers_all():
        dept = (j.get("dept") or {}).get("name", "")
        if not want(UN_DEPT_ORG.get(dept.strip())):
            continue
        out.append(job(org, str(j["jobId"]), j.get("postingTitle") or j.get("jobTitle", ""),
                       "https://careers.un.org/jobSearchDescription/%s?language=en" % j["jobId"],
                       location=", ".join(d.get("description", "").title()
                                          for d in j.get("dutyStation") or []),
                       grade={"CON": "Consultant", "I-1": "Intern"}.get(j.get("jobLevel") or "",
                                                                        j.get("jobLevel") or ""),
                       unit=dept,
                       posted=iso_date(j.get("startDate") or ""),
                       deadline=_un_deadline(j.get("endDate") or ""),
                       deadline_at=instant(j.get("endDate") or "")))
    return out
