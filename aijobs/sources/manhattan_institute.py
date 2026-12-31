"""Manhattan Institute - Greenhouse board "manhattaninstituteforpolicyresearchinc"
(embedded on manhattan.institute/careers)."""
from scraper.boards import greenhouse, roles

ORG = "Manhattan Institute"


def fetch():
    return roles(ORG, greenhouse(ORG, "manhattaninstituteforpolicyresearchinc"))
