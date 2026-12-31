"""California Policy Lab (UC Berkeley and UCLA) - its own careers page (capolicylab.org/careers/, a WordPress
"Vacancies" list: title linking to the posting page, date posted); applications go to UC's UCRecruit. The
page text is the description. Raises if the list markup is gone."""
from scraper.boards import roles
from scraper.common import get, html_text, iso_date, job, page_describe as describe, soup, text  # noqa: F401

ORG = "California Policy Lab"
PAGE = "https://capolicylab.org/careers/"


def fetch():
    s = soup(get(PAGE).text)
    ul = s.select_one("ul.post_list_ul")
    if ul is None:
        raise RuntimeError("CPL careers page layout changed")
    out = []
    for li in ul.select("li"):
        a = li.select_one(".posts_grid__title a")
        if a:
            out.append(job(ORG, a["href"].rstrip("/").rsplit("/", 1)[-1], text(a), a["href"],
                           location="California", posted=iso_date(text(li.select_one(".post_date")))))
    return roles(ORG, out)
