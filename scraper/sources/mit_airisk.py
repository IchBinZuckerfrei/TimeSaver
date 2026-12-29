"""MIT AI Risk Initiative / MIT FutureTech - Webflow "Opportunities" page.

airisk.mit.edu/team has no jobs section; the AI Risk Initiative is part of MIT FutureTech, whose
careers page futuretech.mit.edu/opportunities lists every open role as a Webflow CMS card
(.opportunity-card: h1 title + "Learn more" link to /opportunities/<slug>). The cards above them
(.opportunity-pillar-card: "AI Risk Focus", "Economics Focus", ..., each a link to a Jira form) are general
expressions of interest: kept as standing calls ("Expression of Interest - <Focus>", marked standing).
Detail pages are free text; Location / Application deadline are read when given as labelled lines."""
import re

from scraper.common import get, job, soup, text, iso_date, pmap

ORG = "MIT AI Risk"
BASE = "https://futuretech.mit.edu"
LIST = BASE + "/opportunities"

GRADES = (("postdoc", "Postdoctoral"), ("predoctoral", "Predoctoral / Technical Associate"),
          ("technical associate", "Technical Associate"), ("research assistant", "Research Assistant"),
          ("contract", "Contract"))


def _field(lines, label):
    """Value of a 'Label' or 'Label:' line (same line after the colon, else the next line)."""
    for i, ln in enumerate(lines):
        m = re.match(r"(?i)^%s\s*:?\s*(.*)$" % label, ln)
        if m:
            val = m.group(1).strip() or (lines[i + 1] if i + 1 < len(lines) else "")
            return val.strip()
    return ""


def _detail(url):
    try:
        s = soup(get(url).text)
    except Exception:
        return {}  # details are optional
    for t in s(["script", "style", "svg", "nav"]):
        t.decompose()
    lines = s.get_text("\n", strip=True).split("\n")
    return {"location": _field(lines, "Location"),
            "deadline": iso_date(_field(lines, r"(?:Application deadline|Deadline|Apply by)"))}


def fetch():
    s = soup(get(LIST).text)
    cards = []
    for c in s.select(".opportunity-card"):
        a = c.select_one("a[href*='/opportunities/']") or c.find_parent("a", href=True)
        title = text(c.select_one("h1, h2, h3, .resource-item-title"))
        if not a or not title:
            continue
        href = a["href"]
        url = href if href.startswith("http") else BASE + href
        if url not in [u for u, _ in cards]:
            cards.append((url, title))
    out = []
    for c in s.select(".opportunity-pillar-card"):
        focus = text(c)
        a = c if c.name == "a" and c.get("href") else c.find_parent("a", href=True) or c.find("a", href=True)
        if not focus or not a:
            continue
        unit = "MIT AI Risk Initiative" if "ai risk" in focus.lower() else "MIT FutureTech"
        j = job(ORG, "eoi-" + re.sub(r"\W+", "-", focus.lower()).strip("-"), "Expression of Interest - " + focus,
                a["href"], location="Cambridge, MA", unit=unit)
        j["standing"] = True
        out.append(j)
    for (url, title), d in zip(cards, pmap(_detail, [u for u, _ in cards], workers=4)):
        low = title.lower() + " " + url.lower()
        grade = next((g for k, g in GRADES if k in low), "")
        unit = "MIT AI Risk Initiative" if "ai risk" in low or "ai-risk" in low else "MIT FutureTech"
        loc = d.get("location") or "Cambridge, MA"
        out.append(job(ORG, url.rstrip("/").rsplit("/", 1)[-1], title, url,
                       location=loc, grade=grade, unit=unit, deadline=d.get("deadline", "")))
    return out
