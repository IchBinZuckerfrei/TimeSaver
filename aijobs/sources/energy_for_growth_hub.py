"""Energy for Growth Hub - energyforgrowth.org/careers/ (WordPress; the user's link /about/careers/
redirects there). The "Open positions" block is a UIkit accordion: one <li> per position (h4 title,
the posting text in .uk-accordion-content, usually with an apply link), or a single item
"No openings at this time" (the state at the time of writing; fetch then returns []). Postings have
no page of their own, so the URL is the careers page with an anchor and the accordion text is the
description; if the first link inside the text points elsewhere (a PDF, a form) it is used as the URL.
Raises if the "Open positions" block is gone."""
import re

from scraper.boards import roles
from scraper.common import get, html_text, job, soup, text

ORG = "Energy for Growth Hub"
PAGE = "https://energyforgrowth.org/careers/"
NONE = re.compile(r"(?i)no (current )?(openings|vacancies|open positions)")


def fetch():
    s = soup(get(PAGE).text)
    h2 = s.find("h2", string=re.compile(r"(?i)open positions"))
    if not h2 or not h2.find_parent().find("ul"):
        raise RuntimeError("Energy for Growth Hub: 'Open positions' block not found")
    out = []
    for li in h2.find_parent().find("ul").find_all("li", recursive=False):
        title = text(li.select_one("h4, .uk-accordion-title"))
        if not title or NONE.search(title):
            continue
        body = li.select_one(".uk-accordion-content")
        a = body.find("a", href=True) if body else None
        slug = re.sub(r"[^a-z0-9]+", "-", title.lower()).strip("-")
        out.append(job(ORG, slug, title, a["href"] if a and a["href"].startswith("http") else
                       PAGE + "#" + slug, description=html_text(str(body)) if body else ""))
    return roles(ORG, out)
