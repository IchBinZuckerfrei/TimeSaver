"""OpenArt - Ashby public job board (jobs.ashbyhq.com/openart). Watch list."""
from aijobs.boards import ashby
from scraper.boards import roles

ORG = "OpenArt"


def fetch():
    return roles(ORG, ashby(ORG, "openart"))
