"""William T. Grant Foundation - own page, wtgrantfoundation.org/about/careers ("Current Openings").

The page carries each opening inline (no posting pages): a bold 1.75em <p> with the title, followed by
the description and "How to apply" (CV and cover letter by email) up to the next such title. url is
the page plus a #slug fragment. No dates are stated. Without the "Current Openings" heading the page
has none, so []; raises if the page body container is gone."""
import re

from scraper.boards import roles
from scraper.common import get, html_text, job, soup, text

ORG = "William T. Grant Foundation"
PAGE = "https://wtgrantfoundation.org/about/careers"


def _is_title(el):
    return el.name == "p" and "font-size: 1.75em" in (el.get("style") or "")


def fetch():
    s = soup(get(PAGE).text)
    bodies = s.select(".post-content--inner")
    if not bodies:
        raise RuntimeError("William T. Grant careers page layout changed")
    body = next((b for b in bodies if "current openings" in text(b).lower()), None)
    if body is None:
        return []
    out, cur = [], None
    for el in body.find_all(recursive=False):
        if _is_title(el):
            cur = [text(el), []]
            out.append(cur)
        elif cur is not None:
            cur[1].append(str(el))
    if not out:
        raise RuntimeError("William T. Grant: 'Current Openings' without posting titles")
    jobs = []
    for title, parts in out:
        slug = re.sub(r"[^a-z0-9]+", "-", title.lower()).strip("-")
        jobs.append(job(ORG, slug, title, PAGE + "#" + slug, description=html_text("".join(parts))))
    return roles(ORG, jobs)
