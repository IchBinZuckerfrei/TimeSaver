"""Innovations for Poverty Action (IPA) - poverty-action.org/careers links to /current-opportunities,
a server-rendered Drupal view grouped by region (h1) and, for some regions, by country (a second
view-grouping level); each posting is a link to its own page (/research-associate-45). The list
carries no dates (applications go to ADP), so posted / deadline stay empty; the location is the
group headings (region, country) and describe() reads the posting page. The page has no
"no openings" text to distinguish, so zero postings raises (the view's layout is gone)."""
from scraper.boards import roles
from scraper.common import get, html_text, job, soup, text

ORG = "IPA"
PAGE = "https://poverty-action.org/current-opportunities"


def fetch():
    s = soup(get(PAGE).text)
    out, seen = [], set()
    for g in s.select(".jobs-page .view-grouping"):
        region = text(g.select_one(".view-grouping-header"))
        country = ""
        for el in g.select_one(".view-grouping-content").find_all(["h3", "a"]):
            if el.name == "h3":
                if not el.find("h3"):  # the markup nests h3 in h3
                    country = text(el)
                continue
            href = el.get("href", "")
            if "link-stnd" not in (el.get("class") or []) or href in seen:
                continue
            seen.add(href)
            loc = region if not country else "%s, %s" % (country, region)
            out.append(job(ORG, href.strip("/"), text(el), "https://poverty-action.org" + href,
                           location=loc))
    if not out:
        raise RuntimeError("IPA: no postings found; the page layout changed?")
    return roles(ORG, out)


def describe(j):
    s = soup(get(j["url"]).text)
    return html_text(str(s.select_one("article") or s))
