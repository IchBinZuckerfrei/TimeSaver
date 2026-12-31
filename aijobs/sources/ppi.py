"""Progressive Policy Institute (PPI) - careers page progressivepolicy.org/about/careers/ (the user's
/careers/ redirects there). Server-rendered Bootstrap accordion: h2 section (Policy, Political,
Communications + Operations, Fellowships), then one div.panel per position (h4.panel-title = title, the
panel body = the full description, with "send ... to info@ppionline.org" or a Google Form as the way to
apply). Positions have no page of their own, so url is the careers page with the panel's anchor.
All based in Washington, D.C. (the page says so). No dates."""
import re

from scraper.boards import roles
from scraper.common import get, html_text, job, soup, text

ORG = "PPI"
PAGE = "https://www.progressivepolicy.org/about/careers/"


def fetch():
    s = soup(get(PAGE).text)
    if not s.find("h2", string=re.compile("Full Time Positions")):
        raise RuntimeError("PPI careers page layout changed")
    out = []
    for p in s.select("div.panel"):
        h = p.select_one(".panel-title")
        a = p.select_one("a[href^='#collapse']")
        if not h or not a:
            continue
        sec = p.find_previous("h2")
        out.append(job(ORG, a["href"][1:], text(h), PAGE + a["href"], location="Washington, DC",
                       unit=text(sec), description=html_text(str(p.select_one(".panel-collapse") or p))))
    return roles(ORG, out)
