"""fal - Ashby public job board (jobs.ashbyhq.com/fal-ai). Watch list."""
from aijobs.boards import ashby
from scraper.boards import roles

ORG = "fal"


def fetch():
    return roles(ORG, ashby(ORG, "fal-ai"))
