"""UNRWA - international and local (area staff) posts and consultancies all go through
careers.un.org."""
from scraper.common import un_careers_jobs, un_describe as describe  # noqa: F401 (used by details.py)

ORG = "UNRWA"


def fetch():
    return un_careers_jobs(ORG, lambda o: o == ORG)
