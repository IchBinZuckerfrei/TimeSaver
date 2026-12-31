"""Rennie Center for Education Research & Policy - page renniecenter.org/employment (Drupal). Its
article holds the posting(s): a bold title, a paragraph of description and "To Apply: send a resume to
...", then a closing "Internships" paragraph (a standing invitation, not a posting). Postings have no page
of their own (url = the employment page). Boston-area (Massachusetts) organization; location is not
stated per posting. Returns [] if the article no longer has a posting title; raises if it is gone."""
from scraper.boards import roles
from scraper.common import get, job, soup, text

ORG = "Rennie Center"
PAGE = "https://www.renniecenter.org/employment"


def fetch():
    a = soup(get(PAGE).text).select_one("article .field--name-body")
    if a is None:
        raise RuntimeError("Rennie employment page layout changed")
    title = text(a.select_one("p strong"))
    if not title or title.lower().startswith("internship"):
        return []
    body = []
    for p in a.find_all("p"):
        t = text(p)
        if t.lower().startswith("internships"):
            break
        if t:
            body.append(t)
    return roles(ORG, [job(ORG, title.lower().replace(" ", "-"), title, PAGE, location="Massachusetts",
                           description="\n\n".join(body[1:]) or "\n\n".join(body))])
