"""UNOPS vacancies from its Avature careers portal.

https://careers.unops.org/careersmarketplace/SearchJobs is server-rendered HTML
(fixed 6 results per page, paged with ?jobOffset=N). Each card gives title, link,
duty station, seniority level and the posting end date. The portal's RSS feed
(/SearchJobs/feed/, newest 20 only) supplies posting dates where available.
Every posting page states "Applications to vacancies must be received before midnight
Copenhagen time (CET) on the closing date of the announcement", so deadline_at is 23:59
Copenhagen time on the Posting End Date.
"""
import re
from email.utils import parsedate_to_datetime

from bs4 import BeautifulSoup

from scraper.common import TIMEOUT, iso_date, job, local_instant, session

ORG = "UNOPS"
BASE = "https://careers.unops.org/careersmarketplace"


def _feed_dates():
    dates = {}
    try:
        r = session.get(BASE + "/SearchJobs/feed/", timeout=TIMEOUT)
        r.raise_for_status()
        soup = BeautifulSoup(r.content, "xml")
        for it in soup.find_all("item"):
            link = it.find("link")
            pub = it.find("pubDate")
            if link and pub:
                m = re.search(r"/(\d+)/?$", link.get_text(strip=True))
                if m:
                    dates[m.group(1)] = parsedate_to_datetime(pub.get_text(strip=True)).strftime("%Y-%m-%d")
    except Exception:
        pass  # posting dates are a nice-to-have
    return dates


def fetch():
    posted = _feed_dates()
    out, seen, offset, total = [], set(), 0, None
    while total is None or offset < total:
        r = session.get(BASE + "/SearchJobs/", params={"jobOffset": offset}, timeout=TIMEOUT)
        r.raise_for_status()
        soup = BeautifulSoup(r.text, "lxml")
        if total is None:
            m = re.search(r"(\d+)\s+results", soup.get_text(" "))
            total = int(m.group(1)) if m else 0
        cards = soup.select("article.article--result")
        if not cards:
            break
        for card in cards:
            a = card.select_one(".article__header__text__title a")
            if not a or not a.get("href"):
                continue
            url = a["href"]
            m = re.search(r"/(\d+)/?$", url)
            jid = m.group(1) if m else url
            if jid in seen:
                continue
            seen.add(jid)

            def field(cls):
                el = card.find("span", class_="list-item-" + cls)
                return el.get_text(" ", strip=True) if el else ""

            # the card heading is the short position title; the share buttons carry
            # the full posting title, e.g. "Share Administration Associate (Executive
            # Support to the Director) on Facebook"
            title = a.get_text(" ", strip=True)
            for el in card.find_all(attrs={"aria-label": True}):
                m = re.match(r"Share (.+) on (?:Facebook|LinkedIn|X)$", el["aria-label"])
                if m:
                    title = m.group(1)
                    break

            deadline = iso_date(field("posted"))
            out.append(job(ORG, jid, title, url,
                           location=field("Duty Station"),
                           grade=field("Seniority Level"),
                           posted=posted.get(jid, ""),
                           # the card's date (class "list-item-posted") is the Posting End Date
                           deadline=deadline,
                           deadline_at=local_instant(deadline, "23:59", "Europe/Copenhagen")))
        offset += len(cards)
    return out
