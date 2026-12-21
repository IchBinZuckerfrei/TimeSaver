"""Pika - Ashby public job board (jobs.ashbyhq.com/pika). Watch list."""
from aijobs.boards import ashby
from scraper.boards import roles

ORG = "Pika"


def fetch():
    return roles(ORG, ashby(ORG, "pika"))
