"""AfterQuery - human data for AI labs; Ashby public job board (jobs.ashbyhq.com/AfterQuery,
linked from afterquery.com/careers). Watch list."""
from aijobs.boards import ashby
from scraper.boards import roles

ORG = "AfterQuery"


def fetch():
    return roles(ORG, ashby(ORG, "AfterQuery"))
