"""FAR.AI - Ashby public job board API (board: far.ai).

far.ai/careers embeds the Ashby board jobs.ashbyhq.com/far.ai. The API returns every listed
posting with its full description HTML; Ashby has no closing date. The "General Expression
of Interest" posting is dropped (boards.roles)."""
from scraper.boards import ashby, roles

ORG = "FAR.AI"


def fetch():
    return roles(ORG, ashby(ORG, "far.ai"))
