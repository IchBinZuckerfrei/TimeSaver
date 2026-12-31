"""Walton Family Foundation - own page, waltonfamilyfoundation.org/careers ("Open Positions").

On 2026-12-31 the page said "There are currently no open positions", so this returns []. Its
listing markup when positions exist is not known: if the "Open Positions" heading is there but
the no-openings sentence is not, it raises so that someone looks at the page (layout change or
new openings) instead of silently returning nothing."""
from scraper.common import get, text, soup

ORG = "Walton Family Foundation"
PAGE = "https://www.waltonfamilyfoundation.org/careers"


def fetch():
    t = text(soup(get(PAGE).text)).lower()
    if "open positions" not in t:
        raise RuntimeError("Walton careers page layout changed")
    if "no open positions" in t:
        return []
    raise RuntimeError("Walton careers page lists openings (or changed): module needs a listing parser")
