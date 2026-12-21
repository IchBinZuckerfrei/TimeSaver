"""Rippling - Rippling's own ATS (ats.rippling.com/rippling/jobs). Watch list."""
from aijobs.boards import rippling
from scraper.boards import roles

ORG = "Rippling"


def fetch():
    return roles(ORG, rippling(ORG, "rippling"))
