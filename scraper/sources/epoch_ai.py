"""Epoch AI - Lever public postings API (account: epoch-ai).

epoch.ai/about/careers links each role to jobs.lever.co/epoch-ai/<id>. The API returns every
published posting with its full description; Lever has no closing date. The standing
"Expression of Interest" posting is dropped (boards.roles)."""
from scraper.boards import lever, roles

ORG = "Epoch AI"


def fetch():
    return roles(ORG, lever(ORG, "epoch-ai"))
