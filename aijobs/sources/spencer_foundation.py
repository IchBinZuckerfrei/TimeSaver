"""Spencer Foundation - own server-rendered page, spencer.org/opportunities ("Current Opportunities").

Each opening is a card (a[href^=/opportunities/]) with its title in h5; the posting page states
"Posted MM/DD/YYYY" and has the description (describe). The foundation is in Chicago but the
cards give no location. Raises if the opportunities block is gone; no cards returns []."""
import re
from urllib.parse import urljoin

from scraper.boards import roles
from scraper.common import get, html_text, iso_date, job, pmap, soup, text

ORG = "Spencer Foundation"
PAGE = "https://www.spencer.org/opportunities"


def _posted(url):
    t = get(url).text
    m = re.search(r"Posted\s+(\d{1,2})/(\d{1,2})/(\d{4})", html_text(t))
    return (iso_date("%s-%02d-%02d" % (m.group(3), int(m.group(1)), int(m.group(2)))) if m else "",
            html_text(t))


def fetch():
    s = soup(get(PAGE).text)
    box = s.select_one("#opportunities")
    if box is None:
        raise RuntimeError("Spencer opportunities block (#opportunities) is gone")
    cards = [(urljoin(PAGE, a["href"]), text(a.select_one("h5"))) for a in box.select('a[href^="/opportunities/"]')]
    out = []
    for (url, title), (posted, body) in zip(cards, pmap(lambda c: _posted(c[0]), cards, 4)):
        out.append(job(ORG, url.rstrip("/").rsplit("/", 1)[-1], title, url, posted=posted,
                       description=body))
    return roles(ORG, out)
