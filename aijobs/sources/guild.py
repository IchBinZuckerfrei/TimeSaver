"""Guild (Guild Education) - Greenhouse board "guild" (boards-api.greenhouse.io/v1/boards/guild; postings
are shown on guild.com/open-positions-at-guild?gh_jid=<id>)."""
from scraper.boards import greenhouse, roles

ORG = "Guild"


def fetch():
    return roles(ORG, greenhouse(ORG, "guild"))
