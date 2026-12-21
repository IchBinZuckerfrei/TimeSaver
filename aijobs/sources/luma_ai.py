"""Luma AI - Ashby public job board (jobs.ashbyhq.com/lumaai). Watch list."""
from aijobs.boards import ashby
from scraper.boards import roles

ORG = "Luma AI"


def fetch():
    return roles(ORG, ashby(ORG, "lumaai"))
