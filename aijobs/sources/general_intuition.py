"""General Intuition - world models from game video, spun out of Medal; Ashby public
job board shared with Medal (jobs.ashbyhq.com/generalintuition-medal). Watch list."""
from aijobs.boards import ashby
from scraper.boards import roles

ORG = "General Intuition"


def fetch():
    return roles(ORG, ashby(ORG, "generalintuition-medal"))
