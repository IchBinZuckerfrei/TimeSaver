"""District Leadership Design Lab (University of Washington College of Education) - UW's staff careers,
Workday (wd5.myworkdaysite.com/recruiting/uw/UWHires). No jobs page of its own. Searched by "District
Leadership Design Lab" and "DLDL" (word search; every hit's posting JSON is read) and kept only if the
title or text names the lab. Zero now, so []."""
from aijobs.boards_i import workday_search
from scraper.boards import roles
from aijobs.boards_i import myworkday_describe as describe  # noqa: F401 (used by details.py)

ORG = "District Leadership Design Lab"


def fetch():
    return roles(ORG, workday_search(ORG, "wd5.myworkdaysite.com", "uw", "UWHires",
                                     ["District Leadership Design Lab", "DLDL"],
                                     [r"District Leadership Design Lab", r"\bDLDL\b"]))
