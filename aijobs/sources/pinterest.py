"""Pinterest - Greenhouse public job board (boards-api.greenhouse.io/v1/boards/pinterest), the system behind
pinterestcareers.com/jobs (apply links carry gh_jid). Watch list (private sector)."""
from scraper.boards import greenhouse, roles

ORG = "Pinterest"


def fetch():
    return roles(ORG, greenhouse(ORG, "pinterest"))
