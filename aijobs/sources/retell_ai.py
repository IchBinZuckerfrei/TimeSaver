"""Retell AI - voice AI agents for call centers; Ashby public job board
(jobs.ashbyhq.com/retell-ai, linked from retellai.com/careers). Watch list."""
from aijobs.boards import ashby
from scraper.boards import roles

ORG = "Retell AI"


def fetch():
    return roles(ORG, ashby(ORG, "retell-ai"))
