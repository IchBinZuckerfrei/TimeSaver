"""Thomas B. Fordham Institute - fordhaminstitute.org/about/careers (Drupal). The page has a Drupal view
(div.view-careers) under the "Job Openings" heading; when empty it says "There are no opportunities available at this time". It returns []
then. The layout of a filled list is not known (none seen), so a view with neither that sentence nor posting links raises (and so does a page without the view), to show up as a failing source."""
from scraper.boards import roles
from scraper.common import get, job, soup, text

ORG = "Fordham Institute"
PAGE = "https://fordhaminstitute.org/about/careers"


def fetch():
    s = soup(get(PAGE).text)
    box = s.select_one(".view-careers")
    if box is None:
        raise RuntimeError("Fordham careers page layout changed")
    if "no opportunities available" in box.get_text().lower():
        return []
    out = []
    for a in box.find_all("a", href=True):
        if "/about/careers/" in a["href"] or "/careers/" in a["href"]:
            url = a["href"] if a["href"].startswith("http") else "https://fordhaminstitute.org" + a["href"]
            out.append(job(ORG, url.rstrip("/").rsplit("/", 1)[-1], text(a), url))
    if not out:
        raise RuntimeError("Fordham careers page: job list not recognised")
    return roles(ORG, out)
