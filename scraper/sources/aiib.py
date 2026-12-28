"""Asian Infrastructure Investment Bank - SAP SuccessFactors "Unify" career site jobs.aiib.org, plus
the "Future Opportunities" on aiib.org's own vacancy page.

List: successfactors_unify (POST /services/recruiting/v1/jobs). The site only serves the
en_US locale (en_GB returns no jobs); dates are M/D/YY. unifiedStandardEnd matches the
"Posting End Date" on the posting pages; "[Future Opportunity]" talent-pool postings have
no end date. Grade and department are not in the list fields the adapter reads.

aiib.org/en/opportunities/career/job-vacancies/staff/index.html lists AIIB's Future Opportunities
(talent pools, "for pooling only") as table rows: title, a requirement note, department, recruitment
type, location and a link to a page with the description and an "APPLY NOW" link to the
SuccessFactors requisition (jobId). Some are not on jobs.aiib.org (found 2026-12-28 from the user's
list), so they are read too; the requisition id in the "APPLY NOW" link (jobId=N or jobs.aiib.org/job/
.../N-en_US/) is the id, so the ones on both lists appear once. All talent pools are marked
"standing" (kept; run.standing_deadline closes them two months after posting).

Closing time: the posting pages give the end date only (no time or zone). The user asked (2026-12-27)
to read such a date in Beijing time (HQ), so DEADLINE_TZ makes run.py set deadline_at to 23:59 there.
Descriptions come from the posting page (page_describe), or the aiib.org page for Future Opportunities.
"""
import re
from urllib.parse import urljoin

from scraper.common import get, job, pmap, soup, successfactors_unify, text

ORG = "AIIB"
DEADLINE_TZ = "Asia/Shanghai"  # Beijing: a date-only deadline closes at 23:59 here (run.zone_deadline)
FUTURE_PAGE = "https://www.aiib.org/en/opportunities/career/job-vacancies/staff/index.html"
POOL = re.compile(r"(?i)\[future opportunity\]|for pooling only|talent pool")


def _future_detail(url):
    s = soup(get(url).text)
    # "APPLY NOW" goes to the requisition: ...jobreqcareer?jobId=6331 or jobs.aiib.org/job/<slug>/6541-en_US/
    hrefs = [a["href"] for a in s.select("a[href]")]
    m = next(filter(None, (re.search(r"jobId=(\d+)|jobs\.aiib\.org/job/[^/]+/(\d+)-", h) for h in hrefs)), None)
    for t in s.select("script, style, nav, header, footer"):
        t.decompose()
    body = " ".join(s.get_text(" ").split())
    i = body.find("Scan to share on WeChat")
    j = body.find("ALL CURRENT VACANCIES")
    return (m.group(1) or m.group(2) if m else ""), body[i + 23 if i >= 0 else 0: j if j > 0 else None].strip()


def _future():
    rows, seen = [], set()
    for ul in soup(get(FUTURE_PAGE).text).select("ul.table-row"):
        a = ul.select_one("a.viewLink[href*='future-job-details']")
        if not a or a["href"] in seen:
            continue
        seen.add(a["href"])
        cols = [text(c) for c in ul.select(".jType")]  # department, recruitment type, location
        rows.append((urljoin(FUTURE_PAGE, a["href"]), text(ul.select_one(".pCopy1")), cols))
    out = []
    for (url, title, cols), (jid, desc) in zip(rows, pmap(lambda r: _future_detail(r[0]), rows, workers=4)):
        out.append(job(ORG, jid or url.rsplit("/", 1)[-1].replace(".html", ""), title, url,
                       location=cols[2] if len(cols) > 2 else "", unit=cols[0] if cols else "",
                       description=desc))
        out[-1]["standing"] = True  # the page lists only Future Opportunities (talent pools)
    return out


def fetch():
    out = successfactors_unify(ORG, "https://jobs.aiib.org", "en_US")
    ids = {j["id"] for j in out}
    try:
        out += [j for j in _future() if j["id"] not in ids]
    except Exception as e:  # the extra page must not cost the main list
        print("AIIB: Future Opportunities page failed: %s: %s" % (type(e).__name__, str(e)[:200]))
    for j in out:
        if POOL.search(j["title"]):
            j["standing"] = True
    return out
