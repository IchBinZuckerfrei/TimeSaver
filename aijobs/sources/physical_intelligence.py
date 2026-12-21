"""Physical Intelligence - Ashby public job board (jobs.ashbyhq.com/physicalintelligence). Watch list."""
from aijobs.boards import ashby
from scraper.boards import roles

ORG = "Physical Intelligence"


def fetch():
    return roles(ORG, ashby(ORG, "physicalintelligence"))
