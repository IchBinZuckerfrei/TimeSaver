"""Palantir - Lever public postings API (api.lever.co/v0/postings/palantir), the system behind
palantir.com/careers (jobs.lever.co/palantir). All offices; ~hundreds of postings."""
from scraper.boards import lever, roles

ORG = "Palantir"


def fetch():
    return roles(ORG, lever(ORG, "palantir"))
