"""Education Strategy Group - BambooHR (edstrategy.bamboohr.com), embedded on
edstrategy.org/who-we-are/work-with-us/ (the careers page edstrategy.org/careers/ answers 500;
robots.txt allows everything, Crawl-delay 10). Public JSON via aijobs.boards_c.bamboohr; the
list has no dates, the description is read from the posting's detail JSON."""
from aijobs.boards_c import bamboohr, describe_bamboohr as describe  # noqa: F401
from scraper.boards import roles

ORG = "Education Strategy Group"


def fetch():
    return roles(ORG, bamboohr(ORG, "edstrategy"))
