"""Together AI - Greenhouse public job board (job-boards.greenhouse.io/togetherai). Watch list."""
from scraper.boards import greenhouse, roles

ORG = "Together AI"


def fetch():
    return roles(ORG, greenhouse(ORG, "togetherai"))
