"""Notion - Ashby public job board (jobs.ashbyhq.com/notion). Watch list."""
from aijobs.boards import ashby
from scraper.boards import roles

ORG = "Notion"


def fetch():
    return roles(ORG, ashby(ORG, "notion"))
