"""Dropbox - Greenhouse public job board (boards-api.greenhouse.io/v1/boards/dropbox), the system behind
jobs.dropbox.com/all-jobs (listing pages carry gh_jid). Watch list (private sector)."""
from scraper.boards import greenhouse, roles

ORG = "Dropbox"


def fetch():
    return roles(ORG, greenhouse(ORG, "dropbox"))
