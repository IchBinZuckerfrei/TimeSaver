"""Physical Superintelligence - Ashby public job board (jobs.ashbyhq.com/psi). Watch list."""
from aijobs.boards import ashby
from scraper.boards import roles

ORG = "Physical Superintelligence"


def fetch():
    return roles(ORG, ashby(ORG, "psi"))
