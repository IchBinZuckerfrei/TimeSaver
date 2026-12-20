"""IARC (International Agency for Research on Cancer, Lyon) - advertises on WHO's Taleo
career section (careers.who.int, section "ex"); iarc.who.int only links there and leaves
out its roster calls. The postings come from the WHO module's crawl, shared within a run,
split off by who.is_iarc (Lyon postings outside WHO's "HQ/..." units).
"""
from scraper.sources import who

ORG = "IARC"


def fetch():
    return who.jobs(ORG, iarc=True)
