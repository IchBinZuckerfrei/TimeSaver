"""Community College Research Center (CCRC, Teachers College, Columbia) - its employment page
(ccrc.tc.columbia.edu/about-us/employment.html): an Elementor accordion under "Current Openings" (one item
per opening, the whole description inside; a "There are no job openings at this time" text sits in a widget
hidden on every device while an opening is listed). Applications go to TC's portal (TC login), so the page is
the posting's url. Raises if the "Current Openings" heading or accordion is gone. Today's one item is a
federal work-study student role for TC students."""
import re

from scraper.boards import roles
from scraper.common import get, html_text, job, soup, text

ORG = "CCRC"
PAGE = "https://ccrc.tc.columbia.edu/about-us/employment.html"


def fetch():
    s = soup(get(PAGE).text)
    if not any("Current Openings" in text(h) for h in s.select("h2")):
        raise RuntimeError("CCRC employment page layout changed")
    acc = s.select_one(".e-n-accordion")
    items = acc.select("details.e-n-accordion-item") if acc else []
    if acc is None and "no job openings" not in s.get_text().lower():
        raise RuntimeError("CCRC employment page layout changed")
    out = []
    for d in items:
        title = text(d.select_one(".e-n-accordion-item-title-text"))
        body = d.select_one("[role=region], .elementor-widget-container") or d
        out.append(job(ORG, re.sub(r"\W+", "-", title.lower()).strip("-"), title,
                       PAGE + "#" + (d.get("id") or ""), location="New York, NY",
                       description=html_text(str(d))))
    return roles(ORG, out)
