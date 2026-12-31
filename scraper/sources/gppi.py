"""GPPi (Global Public Policy Institute, Berlin) - gppi.net/about/jobs-internships.

One CMS page with a rich-text block: under "Apply for an Open Vacancy" and "Interning With Us"
it says "There are currently no open vacancies." / "(Currently, no internship opportunities)"
when nothing is open, and otherwise (never seen yet) links the postings there. Every link in
those two sections that leads off the team / contact pages, mailto and anchors is taken as a
posting; its page text is the description (default describe). Berlin; no grade or deadline
structured (a posting page may state one, read by the JD pass)."""
from scraper.common import get, job, soup, text

ORG = "GPPi"
BASE = "https://gppi.net"
PAGE = BASE + "/about/jobs-internships"
SKIP = ("/team/", "/about/contact", "/about/jobs-internships", "mailto:", "tel:", "#")


def fetch():
    s = soup(get(PAGE).text)
    block = s.select_one(".wysiwyg")
    if block is None:
        raise RuntimeError("GPPi jobs page layout changed (.wysiwyg not found)")
    out, seen, section = [], set(), ""
    for el in block.find_all(["h2", "h3", "h4", "p", "ul", "ol"]):
        if el.name in ("h2", "h3", "h4"):
            section = text(el).lower()
            continue
        if "vacanc" not in section and "intern" not in section:
            continue
        for a in el.find_all("a", href=True):
            href = a["href"].strip()
            if any(k in href for k in SKIP) or not text(a):
                continue
            url = href if href.startswith("http") else BASE + "/" + href.lstrip("/")
            if not url.startswith(BASE) or url in seen:
                continue
            seen.add(url)
            out.append(job(ORG, url.rstrip("/").rsplit("/", 1)[-1], text(a), url, location="Berlin"))
    return out
