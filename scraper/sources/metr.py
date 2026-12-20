"""METR (Model Evaluation & Threat Research) - Lever public postings API (account: metr).

metr.org/careers lists the same roles as cards linking to jobs.lever.co/metr/<id>. The API
returns every published posting with its full description; Lever has no closing date.
The "General Expression of Interest" posting is dropped (boards.roles)."""
from scraper.boards import lever, roles

ORG = "METR"


def fetch():
    return roles(ORG, lever(ORG, "metr"))
