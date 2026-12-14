"""UN Secretariat careers portal (careers.un.org). Entities tracked separately
(UNEP, UN-Habitat, ...) are excluded here and reported under their own name."""
from scraper.common import un_careers_jobs

ORG = "UN Careers"


def fetch():
    return un_careers_jobs(ORG, lambda o: o is None)
