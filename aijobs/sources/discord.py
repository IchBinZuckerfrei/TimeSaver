"""Discord - Greenhouse public job board (job-boards.greenhouse.io/discord). Watch list."""
from scraper.boards import greenhouse, roles

ORG = "Discord"


def fetch():
    return roles(ORG, greenhouse(ORG, "discord"))
