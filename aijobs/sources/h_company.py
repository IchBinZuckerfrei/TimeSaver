"""H Company - Ashby public job board (jobs.ashbyhq.com/hcompany). Watch list."""
from aijobs.boards import ashby
from scraper.boards import roles

ORG = "H Company"


def fetch():
    return roles(ORG, ashby(ORG, "hcompany"))
