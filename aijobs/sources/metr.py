"""METR (Model Evaluation & Threat Research) - Lever public postings API (jobs.lever.co/metr),
the same board scraper/sources/metr.py reads for the 国际组织 tab; listed on both tabs at the
user's request (2026-12-24). Watch list, so every posting stays."""
from scraper.boards import lever, roles

ORG = "METR"


def fetch():
    return roles(ORG, lever(ORG, "metr"))
