"""Center for Benefit-Cost Studies of Education (CBCSE; now at Penn GSE, cbcse.org) - Penn's careers site
(Workday, wd1.myworkdaysite.com/recruiting/upenn/careers-at-penn; careers.upenn.edu / jobs.upenn.edu do not
resolve from this Mac). The centre has no jobs page. Searched by "CBCSE" and "Benefit-Cost Studies of
Education" (Workday's search matches words, so every hit's posting JSON is read) and kept only if the
title or text names the centre. Zero now, so []."""
from aijobs.boards_i import workday_search
from scraper.boards import roles
from aijobs.boards_i import myworkday_describe as describe  # noqa: F401 (used by details.py)

ORG = "CBCSE"


def fetch():
    return roles(ORG, workday_search(ORG, "wd1.myworkdaysite.com", "upenn", "careers-at-penn",
                                     ["CBCSE"], [r"\bCBCSE\b", r"Center for Benefit-Cost Studies of Education"]))
