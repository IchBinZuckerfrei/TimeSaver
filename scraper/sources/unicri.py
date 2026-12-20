"""UNICRI - posts through careers.un.org only (its own vacancies page repeats those openings)."""
from scraper.common import un_careers_jobs, un_describe as describe  # noqa: F401 (used by details.py)

ORG = "UNICRI"


def fetch():
    return un_careers_jobs(ORG, lambda o: o == ORG)
