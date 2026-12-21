"""Modal - Ashby public job board (jobs.ashbyhq.com/modal). Watch list."""
from aijobs.boards import ashby
from scraper.boards import roles

ORG = "Modal"


def fetch():
    return roles(ORG, ashby(ORG, "modal"))
