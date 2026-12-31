"""Research Alliance for New York City Schools (NYU Steinhardt) - its careers page
(steinhardt.nyu.edu/research-alliance/about-research-alliance-new-york-city-schools/careers) has an
"Open Positions" block ("There are no open positions at this time" now). NYU's Workday (nyu.wd1) answers scripts
with a Cloudflare challenge, so only this page is read. With openings the block's links become postings;
raises if the "Open Positions" heading is gone."""
from scraper.boards import roles
from scraper.common import get, job, page_describe as describe, soup, text  # noqa: F401

ORG = "Research Alliance for NYC Schools"
PAGE = "https://steinhardt.nyu.edu/research-alliance/about-research-alliance-new-york-city-schools/careers"


def fetch():
    s = soup(get(PAGE).text)
    h = next((x for x in s.select("h2") if "Open Positions" in text(x)), None)
    if h is None:
        raise RuntimeError("Research Alliance careers page layout changed")
    block = h.parent
    if "no open positions" in text(block).lower():
        return []
    out = []
    for a in block.select("a[href]"):
        url = a["href"] if a["href"].startswith("http") else "https://steinhardt.nyu.edu" + a["href"]
        if text(a):
            out.append(job(ORG, url.rstrip("/").rsplit("/", 1)[-1], text(a), url, location="New York, NY"))
    return roles(ORG, out)
