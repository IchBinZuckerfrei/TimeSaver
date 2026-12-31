"""Marzano Research - own WordPress careers page (marzanoresearch.com/about/careers/; the www host
redirects). The page says "No current open positions" when empty; there is no ATS behind it, and no
posting layout has been seen (nothing listed on 2026-12-31). So: returns [] while the page says so
and raises when it no longer does (a posting list now exists and this module must be adapted)."""
from scraper.common import get, text, soup

ORG = "Marzano Research"
PAGE = "https://marzanoresearch.com/about/careers/"


def fetch():
    t = text(soup(get(PAGE).text))
    if "Interested in Joining Our Team" not in t:
        raise RuntimeError("Marzano careers page layout changed: " + PAGE)
    if "no current open positions" in t.lower():
        return []
    raise RuntimeError("Marzano careers page lists something other than 'No current open positions'; "
                       "adapt aijobs/sources/marzano_research.py")
