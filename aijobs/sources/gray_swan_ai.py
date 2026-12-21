"""Gray Swan AI - AI security; Ashby public job board (jobs.ashbyhq.com/Gray%20Swan%20AI). Watch list."""
from aijobs.boards import ashby
from scraper.boards import roles

ORG = "Gray Swan AI"


def fetch():
    return roles(ORG, ashby(ORG, "Gray Swan AI"))
