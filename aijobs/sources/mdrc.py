"""MDRC - UKG Workforce Ready career site (secure6.saashr.com/ta/6162152.careers), linked from
mdrc.org/about/careers ("Apply Now"; mdrc.org/work-us, the user's link, is a 404). Public JSON behind
the site, see aijobs.boards_g.saashr. Titles start with an internal "YYYY-MM:" code, dropped here.
No posting or closing dates are published; typically only a few postings."""
import re

from aijobs.boards_g import saashr, saashr_describe
from scraper.boards import roles

ORG = "MDRC"
COMPANY = "6162152"
describe = saashr_describe(COMPANY)  # used by details.py


def fetch():
    jobs = saashr(ORG, COMPANY)
    for j in jobs:
        j["title"] = re.sub(r"^\d{4}-\d{2}:\s*", "", j["title"])
    return roles(ORG, jobs)
