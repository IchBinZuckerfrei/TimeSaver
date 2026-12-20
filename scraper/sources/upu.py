"""UPU (Universal Postal Union) - posts all vacancies through careers.un.org, under two
department names ("Universal Postal Union(UPU)", "UPU - Legal Affairs Directorate")."""
from scraper.common import un_careers_jobs, un_describe as describe  # noqa: F401 (used by details.py)

ORG = "UPU"


def fetch():
    return un_careers_jobs(ORG, lambda o: o == ORG)
