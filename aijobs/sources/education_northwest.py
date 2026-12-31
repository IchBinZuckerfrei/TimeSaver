"""Education Northwest - Trakstar Hire (educationnorthwest.hire.trakstar.com), linked from
educationnorthwest.org/careers ("Current openings"). Server-rendered list, see
aijobs.boards_g.trakstar; description is the posting page. No dates. Often one or two openings (on
2026-12-31 the only one was a scholarship, not a job). The www host's TLS certificate does not match
(educationnorthwest.org without www works). Education Northwest runs a Regional Educational
Laboratory (REL Northwest) among its projects; postings do not tag it."""
import re

from aijobs.boards_g import trakstar
from scraper.boards import roles
from scraper.common import page_describe as describe  # noqa: F401 (used by details.py)

ORG = "Education Northwest"


def fetch():
    # its board also lists scholarships (not jobs)
    return roles(ORG, [j for j in trakstar(ORG, "educationnorthwest") if not re.search(r"(?i)scholarship", j["title"])])
