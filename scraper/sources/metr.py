"""METR (Model Evaluation & Threat Research) - Lever public postings API (account: metr).

metr.org/careers lists the same roles as cards linking to jobs.lever.co/metr/<id>. The API
returns every published posting with its full description; Lever has no closing date.
The "General Expression of Interest" posting is kept, marked standing (boards.standing)."""
from scraper.boards import lever, standing

ORG = "METR"


def fetch():
    return standing(lever(ORG, "metr"))
