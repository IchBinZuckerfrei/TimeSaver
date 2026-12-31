"""Georgetown Center on Education and the Workforce (CEW) - its careers page (cew.georgetown.edu/about-us/careers/):
"Current Openings:" followed by one block per opening (h3 title, paragraph, a "Full Job Description" PDF).
Blocks whose stated "applications are due <date>" has passed are dropped (the page leaves them up). Georgetown's
Workday (Georgetown_Admin_Careers) answers scripts with a Cloudflare challenge, so Edunomics Lab and FutureEd
(no pages of their own) are not covered. Raises if the "Current Openings" heading is gone."""
import re
from datetime import date, datetime

from scraper.boards import roles
from scraper.common import get, html_text, job, pdf_text, soup, text

ORG = "Georgetown CEW"
PAGE = "https://cew.georgetown.edu/about-us/careers/"


def fetch():
    s = soup(get(PAGE).text)
    head = next((h for h in s.select("h2") if "Current Openings" in text(h)), None)
    if head is None:
        raise RuntimeError("CEW careers page layout changed")
    out = []
    row = head.find_parent(class_="vc_row") or head.parent
    for h3 in row.select("h3"):
        title = text(h3)
        block = h3.find_parent("div", class_="wpb_wrapper") or h3.parent
        body = text(block)
        m = re.search(r"due\s+([A-Z][a-z]+ \d{1,2}, \d{4})", body)
        deadline = ""
        if m:
            d = datetime.strptime(m.group(1), "%B %d, %Y").date()
            if d < date.today():
                continue
            deadline = d.isoformat()
        link = next((a["href"] for a in block.select("a[href]") if "escription" in text(a)), "")
        j = job(ORG, re.sub(r"\W+", "-", title.lower()).strip("-"), title, PAGE, deadline=deadline,
                location="Remote (US)" if "remote" in body.lower() else "Washington, DC",
                description=body + ("\n\n" + pdf_text(link) if link else ""))
        out.append(j)
        if len(out) > 20:
            break
    return roles(ORG, out)
