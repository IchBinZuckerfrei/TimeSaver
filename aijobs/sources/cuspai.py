"""CuspAI - Ashby public job board (jobs.ashbyhq.com/cuspai). Watch list."""
from aijobs.boards import ashby
from scraper.boards import roles

ORG = "CuspAI"


def fetch():
    return roles(ORG, ashby(ORG, "cuspai"))
