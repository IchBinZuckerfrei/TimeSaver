"""Climate Policy Initiative (CPI) - WordPress REST API, post type cpi_jobs.

climatepolicyinitiative.org/about-cpi/careers/ lists the open roles; the same posts come from
/wp-json/wp/v2/cpi_jobs with title, link, publication date and the full description
(content.rendered). The default language returns the English posts; ?lang=pt-br adds the
Portuguese-language postings of the Rio office (the English ones come back under the same
ids, so the two are merged by id). Locations appear only on the careers page
(li#post_<id> .post-offices). No closing dates are published. Moved here from the 国际组织 tab at the user's request (2026-12-31); expressions of interest go
(boards.roles), as on every Private Sector board."""
import html

from scraper.boards import roles
from scraper.common import TIMEOUT, get, iso_date, job, session, soup, text

ORG = "CPI"
SITE = "https://www.climatepolicyinitiative.org"
API = SITE + "/wp-json/wp/v2/cpi_jobs"


def _offices():
    """post id -> office names shown on the careers page (it lists the pt-br posts too)."""
    try:
        s = soup(get(SITE + "/about-cpi/careers/").text)
    except Exception:
        return {}  # locations are a nice-to-have
    out = {}
    for li in s.select('li[id^="post_"]'):
        offices = [text(a) for a in li.select(".post-offices a")] or [text(li.select_one(".post-offices"))]
        out[li["id"][5:]] = ", ".join(x for x in offices if x)
    return out


def fetch():
    posts = {}
    for lang in (None, "pt-br"):
        r = session.get(API, params=dict({"per_page": 100}, **({"lang": lang} if lang else {})),
                        timeout=TIMEOUT)
        r.raise_for_status()
        for p in r.json():
            if p.get("status", "publish") == "publish":
                posts.setdefault(p["id"], p)
    offices = _offices()
    out = []
    for pid, p in posts.items():
        out.append(job(ORG, str(pid), html.unescape((p.get("title") or {}).get("rendered", "")),
                       p.get("link", ""), location=offices.get(str(pid), ""),
                       posted=iso_date(p.get("date") or ""),
                       description=(p.get("content") or {}).get("rendered", "")))
    return roles(ORG, out)
