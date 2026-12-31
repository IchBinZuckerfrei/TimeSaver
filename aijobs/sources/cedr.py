"""Center for Education Data & Research (CEDR, University of Washington) - UW's staff careers, Workday
(wd5.myworkdaysite.com/recruiting/uw/UWHires; www.washington.edu/jobs links to it). CEDR has no jobs page
(cedr.uw.edu does not answer). Searched by "CEDR" (word search; every hit's posting JSON is read) and kept
only if title or text names the centre. Zero now, so []."""
from aijobs.boards_i import workday_search
from scraper.boards import roles
from aijobs.boards_i import myworkday_describe as describe  # noqa: F401 (used by details.py)

ORG = "CEDR"


def fetch():
    return roles(ORG, workday_search(ORG, "wd5.myworkdaysite.com", "uw", "UWHires", ["CEDR"],
                                     [r"\bCEDR\b", r"Center for Education Data (&|and) Research"]))
