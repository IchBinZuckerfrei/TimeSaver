"""Sequoia Climate Foundation - sequoiaclimate.org/careers/ (WordPress / Divi). Each opening is a
toggle (h5.et_pb_toggle_title, then .et_pb_toggle_content with Location / Type / Status /
Compensation lines and the full posting). Postings have no page of their own (the "Apply" links go
to LinkedIn, which isn't read), so the URL is the careers page with an anchor and the toggle text is
the description. The linked Paylocity board (recruiting.paylocity.com, module 39626) returned no
jobs in its page data when checked, so the page is the source. Fewer toggles than zero is
normal (returns []); raises if the page has no toggle container at all."""
import re

from scraper.boards import roles
from scraper.common import get, html_text, job, soup, text

ORG = "Sequoia Climate Foundation"
PAGE = "https://sequoiaclimate.org/careers/"


def _field(body, label):
    m = re.search(r"(?im)^\s*%s:\s*(.+)$" % label, body)
    return m.group(1).strip() if m else ""


def fetch():
    s = soup(get(PAGE).text)
    if not s.select_one("#our-team, .et_pb_section"):
        raise RuntimeError("Sequoia Climate Foundation: careers page layout changed")
    out = []
    for t in s.select(".et_pb_toggle"):
        h = t.select_one(".et_pb_toggle_title")
        body = t.select_one(".et_pb_toggle_content")
        if not h or not body:
            continue
        title = text(h)
        content = html_text(str(body))
        slug = re.sub(r"[^a-z0-9]+", "-", title.lower()).strip("-")
        out.append(job(ORG, slug, title, PAGE + "#" + slug, location=_field(content, "Location"),
                       grade=_field(content, "Status"), description=content))
    return roles(ORG, out)
