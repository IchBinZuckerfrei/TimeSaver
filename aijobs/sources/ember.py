"""Ember (energy think tank) - WordPress careers page, ember-energy.org/about/careers/#vacancies.

Each vacancy is an a.card tagged "Careers" (.cardtitle; .card-sub-title with "Location:" and
"Closing Date: DD/MM/YYYY") linking to /latest-updates/<slug>. The list keeps cards after
they close, so cards whose closing date has passed (London time) are dropped. The remaining
posting pages (a handful) are read as well: their "Application Pack" box either says "This
role has now closed" (dropped too, even when the card's date is later) or states the closing
time, e.g. "4 January 2027 at 4 pm (UK time)", which gives deadline_at. The page text is
also the description. Applications go to Workable (apply.workable.com/ember-1), which has no
closing dates, so the page is the better source. Moved here from the 国际组织 tab at the user's request
(2026-12-31: 「ember也是挪到private」); expressions of interest go, as on every Private Sector board
(boards.roles)."""
import re
from datetime import datetime
from zoneinfo import ZoneInfo

from scraper.boards import roles
from scraper.common import get, html_text, iso_date, job, local_instant, pmap, soup, text

ORG = "Ember"
PAGE = "https://ember-energy.org/about/careers/"
TZ = "Europe/London"
DROPPED = {}  # reason -> count in the last fetch (for test reports)


def _field(sub, label):
    m = re.search(r"%s:\s*(.*?)(?:\s+\w[\w ]*:|$)" % label, sub, re.I)
    return m.group(1).strip() if m else ""


def _time(s):
    """'at 4 pm (UK time)' / '23:59' -> 'HH:MM'; '' if no time."""
    m = re.search(r"(?i)\b(\d{1,2})(?:[:.](\d{2}))?\s*([ap])\.?\s*m\b", s)
    if m:
        return "%02d:%s" % (int(m.group(1)) % 12 + (12 if m.group(3).lower() == "p" else 0),
                            m.group(2) or "00")
    m = re.search(r"\b([01]?\d|2[0-3]):([0-5]\d)\b", s)
    return "%02d:%s" % (int(m.group(1)), m.group(2)) if m else ""


def _detail(url):
    """Posting page: closed?, closing date and time as stated in the Application Pack box, text."""
    try:
        page = get(url).text
    except Exception:
        return {}  # the card alone still makes a posting
    box = ""
    for b in soup(page).select(".sidebarblock"):
        if "application" in text(b.select_one("h3")).lower():
            box = text(b)
    m = re.search(r"(?i)closing date:?\s*(\d{1,2}\s+[a-z]+\s+\d{4})(.{0,40})", box)
    date = iso_date(m.group(1)) if m else ""
    hhmm = _time(m.group(2)) if m and re.search(r"(?i)\b(UK|London|GMT|BST)\b", m.group(2)) else ""
    return {"closed": bool(re.search(r"(?i)role has (now )?closed|no longer accepting", box)),
            "date": date, "time": hhmm, "description": html_text(page)}


def fetch():
    s = soup(get(PAGE).text)
    today = datetime.now(ZoneInfo(TZ)).strftime("%Y-%m-%d")
    cards = []
    for a in s.select('a.card[href*="/latest-updates/"]'):
        if "careers" not in text(a.select_one(".type-tag")).lower():
            continue
        sub = text(a.select_one(".card-sub-title"))
        cards.append((a["href"], text(a.select_one(".cardtitle")),
                      _field(sub, "Location"), iso_date(_field(sub, "Closing Date"), dayfirst=True)))
    DROPPED.clear()
    open_cards = [c for c in cards if not c[3] or c[3] >= today]
    DROPPED["past closing date"] = len(cards) - len(open_cards)
    out = []
    for (url, title, loc, deadline), d in zip(open_cards, pmap(_detail, [c[0] for c in open_cards], 4)):
        if d.get("closed"):
            DROPPED["page says closed"] = DROPPED.get("page says closed", 0) + 1
            continue
        deadline = deadline or d.get("date", "")
        at = local_instant(deadline, d["time"], TZ) if d.get("time") and d.get("date") == deadline else ""
        out.append(job(ORG, url.rstrip("/").rsplit("/", 1)[-1], title, url, location=loc,
                       deadline=deadline, deadline_at=at,
                       description=d.get("description", "")))
    return roles(ORG, out)
