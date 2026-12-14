"""UN Secretariat careers portal (careers.un.org). Entities tracked separately
(UNEP, UN-Habitat, ...) are excluded here and reported under their own name."""
from scraper.common import un_careers_jobs, un_describe as describe  # noqa: F401 (used by details.py)

ORG = "UN Careers"


def fetch():
    return un_careers_jobs(ORG, lambda o: o is None)
