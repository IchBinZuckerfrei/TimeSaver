"""Sakana AI - two lists: sakana.ai/careers (its own server-rendered page; research, product, GTM
and corporate roles, each with its own page) and the Applied team's Workable board (sakana-ai,
behind sakana.ai/applied-careers). Watch list."""
from urllib.parse import urljoin

from scraper.boards import roles
from scraper.common import get, job, soup, text, workable

ORG = "Sakana AI"
CAREERS = "https://sakana.ai/careers/"


def fetch():
    out = []
    for li in soup(get(CAREERS).text).select("ul.career-grid li"):
        a = li.select_one("a.career-card")
        href = a.get("href", "") if a else ""
        if not href.startswith("/careers/") or href.rstrip("/") == "/careers":
            continue  # the Applied card links to the Workable board, read below
        title = li.select_one(".career-card-title")
        badge = li.select_one(".cat-badge")
        out.append(job(ORG, href.strip("/").split("/")[-1], text(title) if title else "",
                       urljoin(CAREERS, href), location="Tokyo, Japan",
                       unit=text(badge) if badge else ""))
    return roles(ORG, out + workable(ORG, "sakana-ai"))
