"""Liquid AI - Ashby public job board (jobs.ashbyhq.com/liquid-ai). Watch list."""
from aijobs.boards import ashby
from scraper.boards import roles

ORG = "Liquid AI"


def fetch():
    return roles(ORG, ashby(ORG, "liquid-ai"))
