"""NCEE (National Center on Education and the Economy) - ncee.org/about/jobs/ (ncee.org/careers/ is a 404).

The page is WordPress text only: "Join our team", the closed Policy-Research Internships note
and a newsletter form; there is no ATS and no list of openings (checked 2026-12-31). The module
returns [] while the page has exactly its known headings, and raises when a heading it doesn't
know appears (an opening or a new layout), so the change shows up as a failing source."""
from scraper.common import get, soup, text

ORG = "NCEE"
PAGE = "https://ncee.org/about/jobs/"
KNOWN = {"Join our team.", "Policy-Research Internships", "Let's connect."}


def fetch():
    s = soup(get(PAGE).text)
    heads = {text(h) for h in s.select("main h1, main h2, main h3, main h4")}
    if not heads & KNOWN:
        raise RuntimeError("NCEE jobs page layout changed")
    unknown = heads - KNOWN
    if unknown:
        raise RuntimeError("NCEE jobs page has new headings (openings?): %s" % sorted(unknown))
    return []
