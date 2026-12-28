"""FAR.AI - Ashby public job board API (board: far.ai).

far.ai/careers embeds the Ashby board jobs.ashbyhq.com/far.ai. The API returns every listed
posting with its full description HTML; Ashby has no closing date. The "General Expression
of Interest" posting is kept, marked standing (boards.standing)."""
from scraper.boards import ashby, standing

ORG = "FAR.AI"


def fetch():
    return standing(ashby(ORG, "far.ai"))
