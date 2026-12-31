"""ExcelinEd (Foundation for Excellence in Education) - WordPress page excelined.org/job-opportunities/
(linked from excelined.org/careers-at-excelined/). Each opening is a div.the-resource with an h1 title, a
teaser paragraph that starts with the employing entity and the location ("Foundation for Excellence in
Education (ExcelinEd)   Remote  About the ...") and a link to /job-opportunities/<slug>/. The
"Continuous Recruitment" block is not a posting. The posting page is the description. No dates."""
import re

from scraper.boards import roles
from scraper.common import get, job, page_describe, soup, text

ORG = "ExcelinEd"
PAGE = "https://excelined.org/job-opportunities/"
describe = page_describe


def _location(teaser):
    # entity, location, then the first section label ("About the", "Job Summary", ...)
    m = re.match(r"(?:Foundation for Excellence in Education \(ExcelinEd\)|ExcelinEd(?: / ExcelinEd in Action)?"
                 r"|ExcelinEd in Action)\s*(.*?)\s*(?:About\b|Job Summary|Position|Summary|Overview|The\b|"
                 r"ExcelinEd\b|$)", teaser)
    return m.group(1).strip() if m else ""


def fetch():
    s = soup(get(PAGE).text)
    if not s.select_one("#featured-resource"):
        raise RuntimeError("ExcelinEd job page layout changed")
    out = []
    for it in s.select("#featured-resource .the-resource"):
        a = it.select_one("a.primary-button-large[href]")
        if not a:
            continue
        out.append(job(ORG, a["href"].rstrip("/").rsplit("/", 1)[-1], text(it.select_one("h1")), a["href"],
                       location=_location(text(it.select_one(".resource-left p")))))
    return roles(ORG, out)
