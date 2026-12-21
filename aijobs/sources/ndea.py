"""Ndea - its own careers page (ndea.com/jobs, a static site; each role has its own page, read by
the default describe()). The standing open call (/jobs/research-open) and the referral page are
not roles. Watch list."""
from urllib.parse import urljoin

from scraper.boards import roles
from scraper.common import get, job, soup, text

ORG = "Ndea"
JOBS = "https://ndea.com/jobs/"
NOT_ROLES = {"refer", "research-open"}


def fetch():
    out = []
    for a in soup(get(JOBS).text).select("h4 a[href*='/jobs/']"):
        slug = a["href"].rstrip("/").split("/")[-1]
        if slug not in NOT_ROLES:
            out.append(job(ORG, slug, text(a), urljoin(JOBS, a["href"])))
    return roles(ORG, out)
