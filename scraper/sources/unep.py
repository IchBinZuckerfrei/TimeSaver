"""UNEP - posts through careers.un.org."""
from scraper.common import un_careers_jobs

ORG = "UNEP"


def fetch():
    return un_careers_jobs(ORG, lambda o: o == ORG)
