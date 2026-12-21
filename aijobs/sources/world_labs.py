"""World Labs - Ashby public job board (jobs.ashbyhq.com/worldlabs). Watch list."""
from aijobs.boards import ashby
from scraper.boards import roles

ORG = "World Labs"


def fetch():
    return roles(ORG, ashby(ORG, "worldlabs"))
