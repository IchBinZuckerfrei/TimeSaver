"""Bank for International Settlements (Basel) - bis.org/about/careers/vacancies.

The list is server-rendered: one a.card-link per vacancy (/vacancy/jr100535), with the title,
"Geographical location" and "Apply by". Each posting page has a sidebar of h6 headings
(Geographical location, Location, Department, Date posted, Application deadline, Contract duration)
and the full description, so it is read too (a handful of postings). The BIS also hires for the
associations it hosts (IAIS, IADI, ...): their name is the Department, kept as the unit.
Applications go to BIS's Workday site, which is not read (bis.org has everything).
The deadline is a date ("end of day", no zone stated), so no deadline_at.
"""
from scraper.common import duration_zh, get, iso_date, job, pmap, soup, text

ORG = "BIS"
BASE = "https://www.bis.org"
LIST = BASE + "/about/careers/vacancies"


def _detail(url):
    s = soup(get(url).text)
    side = {}
    for h in s.select("h6.publication-sidebar__heading"):
        nxt = h.find_next_sibling()
        if nxt is not None:
            side[text(h)] = text(nxt)
    body = s.select("article .text__component")  # the description (the sidebar is apart)
    return side, "\n".join(str(b) for b in body)


def fetch():
    s = soup(get(LIST).text)
    cards, seen = [], set()
    for a in s.select("a.card-link[href^='/vacancy/']"):
        href = a["href"]
        if href in seen:
            continue
        seen.add(href)
        f = {text(li.select_one(".card-highlighted__label")).rstrip(" :"): text(li.select_one(".card-highlighted__value"))
             for li in a.select("li.card-highlighted__item")
             if li.select_one(".card-highlighted__label") and li.select_one(".card-highlighted__value")}
        cards.append((href, text(a.select_one(".card-heading")), f))
    if not cards and "vacanc" not in s.get_text(" ").lower():
        raise RuntimeError("BIS vacancy list not found")
    out = []
    for (href, title, f), (side, desc) in zip(cards, pmap(lambda c: _detail(BASE + c[0]), cards, workers=4)):
        out.append(job(ORG, href.rstrip("/").split("/")[-1].upper(), title, BASE + href,
                       location=side.get("Geographical location") or f.get("Geographical location", ""),
                       unit=side.get("Department", ""),
                       posted=iso_date(side.get("Date posted", ""), dayfirst=True),
                       deadline=iso_date(side.get("Application deadline") or f.get("Apply by", ""), dayfirst=True),
                       duration=duration_zh(side.get("Contract duration", "")),
                       description=desc))
    return out
