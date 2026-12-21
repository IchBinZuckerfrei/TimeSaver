"""Applied Intuition - Ashby public job board (jobs.ashbyhq.com/applied). Watch list."""
from aijobs.boards import ashby
from scraper.boards import roles

ORG = "Applied Intuition"


def fetch():
    return roles(ORG, ashby(ORG, "applied"))
