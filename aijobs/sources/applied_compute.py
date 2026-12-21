"""Applied Compute - Ashby public job board (jobs.ashbyhq.com/Applied%20Compute). Watch list."""
from aijobs.boards import ashby
from scraper.boards import roles

ORG = "Applied Compute"


def fetch():
    return roles(ORG, ashby(ORG, "Applied Compute"))
