"""Wallace Foundation - own page, wallacefoundation.org/careers.

Openings are blocks (h4 title, short summary, "Learn more and apply" link to /<slug>) in the page body;
the linked page is the description (describe). No dates or locations are stated on the list. Raises
if the page has no recognisable career blocks and doesn't say so; the blocks' markup is Tailwind
utility classes, so the parse keys on the "Learn more and apply" buttons instead of class names."""
from urllib.parse import urljoin

from scraper.boards import roles
from scraper.common import get, job, page_describe as describe, soup, text  # noqa: F401

ORG = "Wallace Foundation"
PAGE = "https://wallacefoundation.org/careers"


def fetch():
    s = soup(get(PAGE).text)
    if "careers" not in text(s.title).lower():
        raise RuntimeError("Wallace careers page layout changed")
    out = []
    for a in s.find_all("a", href=True):
        if "learn more and apply" not in text(a).lower():
            continue
        h = a.find_previous("h4")
        title = text(h)
        if not title:
            raise RuntimeError("Wallace careers block layout changed")
        url = urljoin(PAGE, a["href"])
        out.append(job(ORG, url.rstrip("/").rsplit("/", 1)[-1], title, url))
    if not out and "openings" not in text(s).lower():
        raise RuntimeError("Wallace careers page layout changed")
    return roles(ORG, out)
