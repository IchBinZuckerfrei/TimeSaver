"""Apollo Research - Lever public postings API (account: apolloresearch).

apolloresearch.ai/careers renders its job list in the browser from this same API
(api.lever.co/v0/postings/apolloresearch). Full descriptions come with the list; Lever has
no closing date. Moved here from the 国际组织 tab at the user's request (2026-12-31, 「Apollo Research是private」);
expressions of interest go (boards.roles), as on every Private Sector board."""
from scraper.boards import lever, roles

ORG = "Apollo Research"


def fetch():
    return roles(ORG, lever(ORG, "apolloresearch"))
