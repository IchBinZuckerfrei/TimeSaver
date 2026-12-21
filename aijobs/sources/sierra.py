"""Sierra - Ashby public job board (jobs.ashbyhq.com/sierra). Watch list."""
from aijobs.boards import ashby
from scraper.boards import roles

ORG = "Sierra"


def fetch():
    return roles(ORG, ashby(ORG, "sierra"))
