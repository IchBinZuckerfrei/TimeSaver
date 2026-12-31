"""CRPE (Center on Reinventing Public Education, Arizona State University) - its careers page
(crpe.org/careers/): an Elementor posts grid under "CURRENT OPENINGS" (empty now; staff are ASU employees,
whose own Workday asu.wd5.myworkdayjobs.com answers scripts with a Cloudflare challenge). Postings, when there
are any, are the grid's cards linking to a page each. Raises if the heading is gone."""
from scraper.boards import roles
from scraper.common import get, job, page_describe as describe, soup, text  # noqa: F401

ORG = "CRPE"
PAGE = "https://crpe.org/careers/"


def fetch():
    s = soup(get(PAGE).text)
    if "CURRENT OPENINGS" not in s.get_text().upper():
        raise RuntimeError("CRPE careers page layout changed")
    grid = s.select_one(".elementor-widget-posts .elementor-posts-container, .ecs-posts")
    if grid is None:
        raise RuntimeError("CRPE careers page layout changed")
    out = []
    for a in grid.select("article a[href]"):
        t = text(a)
        if t and a["href"].startswith("http") and not any(o["url"] == a["href"] for o in out):
            out.append(job(ORG, a["href"].rstrip("/").rsplit("/", 1)[-1], t, a["href"]))
    return roles(ORG, out)
