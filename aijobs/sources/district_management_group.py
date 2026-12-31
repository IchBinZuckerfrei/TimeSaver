"""District Management Group (DMGroup) - own careers page www.dmgroupk12.com/about/careers.

The page's "Our Open Positions" block (section.career-opportunities div.open-positions) lists each
opening as div.position: title and an "Apply Now" link. The links go to LinkedIn job pages
(linkedin.com/jobs/view/<id>), the only posting URL DMG gives, so the module only reads DMG's own
page: title and that apply link as url; no location, dates or description (LinkedIn is not read).
No openings -> []; the page without the section raises."""
from scraper.boards import roles
from scraper.common import get, job, soup, text

ORG = "District Management Group"
PAGE = "https://www.dmgroupk12.com/about/careers"


def fetch():
    s = soup(get(PAGE).text)
    if s.select_one("section.career-opportunities") is None:
        raise RuntimeError("DMGroup careers page layout changed")
    out = []
    for p in s.select("div.open-positions div.position"):
        a = p.find("a", href=True)
        title = text(p.select_one("p"))
        if a and title:
            out.append(job(ORG, a["href"].split("?")[0].rstrip("/").rsplit("/", 1)[-1], title, a["href"]))
    return roles(ORG, out)
