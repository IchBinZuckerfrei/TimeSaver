"""Apollo Research - Lever public postings API (account: apolloresearch).

apolloresearch.ai/careers renders its job list in the browser from this same API
(api.lever.co/v0/postings/apolloresearch). Full descriptions come with the list; Lever has
no closing date."""
from scraper.boards import lever, standing

ORG = "Apollo Research"


def fetch():
    return standing(lever(ORG, "apolloresearch"))
