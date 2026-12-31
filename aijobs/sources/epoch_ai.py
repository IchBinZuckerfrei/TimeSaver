"""Epoch AI - AI research institute; Lever public postings API (jobs.lever.co/epoch-ai, linked from
epoch.ai/about/careers). Moved here from the 国际组织 tab at the user's request (2026-12-31). Watch list,
so every posting stays (minus this tab's rules)."""
from scraper.boards import lever, roles

ORG = "Epoch AI"


def fetch():
    return roles(ORG, lever(ORG, "epoch-ai"))
