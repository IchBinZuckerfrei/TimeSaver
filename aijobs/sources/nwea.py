"""NWEA - HMH's SuccessFactors career site (careers.hmhco.com, jobs2web classic list). nwea.org/careers
says NWEA is now a division of HMH and sends applicants there ("View openings"); careers.nwea.org, the
user's link, no longer resolves. The site lists all of HMH (about 25 postings) and has no division
field, so the module keeps only postings whose title says NWEA (e.g. "NWEA Account Executive"); NWEA
roles without it in the title are missed. Read through scraper.common.successfactors; description is
the posting page. No closing dates."""
import re

from scraper.boards import roles
from scraper.common import page_describe as describe, successfactors  # noqa: F401 (describe: details.py)

ORG = "NWEA"


def fetch():
    jobs = successfactors(ORG, "https://careers.hmhco.com")
    return roles(ORG, [j for j in jobs if re.search(r"(?i)\bNWEA\b", j["title"])])
