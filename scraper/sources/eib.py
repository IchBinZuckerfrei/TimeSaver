"""European Investment Bank Group (EIB and EIF) - Oracle PeopleSoft HCM candidate gateway
erecruitment.eib.org (one site for both; EIF jobs get unit "EIF").

Two public sources, joined on the job opening id:
- Search page (plain GET, all openings server-rendered): spans with ids SCH_JOB_TITLE$n,
  HRS_APP_JBSCH_I_HRS_JOB_OPENING_ID$n, LOCATION$n ("LU - Luxembourg"), HRS_BU_DESCR$n
  (European Investment Bank / Fund), BEI_CAREER_WRK_DESCR$n (function level = grade, "5/4"),
  BEI_CAREER_WRK_BEI_HRS_JOBCATDESC$n (job category), SCH_OPENED$n and HRS_CLS_DT_DESCR$n
  (dd/mm/yyyy, or "Open Until Filled").
- The site's Atom feed ("RSS Feed" link): one entry per posting with id "<opening>-<seq>",
  the posting link (Page=HRS_APP_JBPST_FL...JobOpeningId=..&PostingSeq=..; the link only
  opens the posting with the right PostingSeq) and the full description HTML as content.
  The feed repeats some entries; we keep one per opening.
The search page's close date is used; the "Deadline for applications" sentence in the text
sometimes disagrees with it. Openings only in the feed get their fields from the feed.

Closing time: none is stated, so deadline_at stays empty.
"""
import re
import threading

from bs4 import BeautifulSoup

from scraper.common import get, iso_date, job

ORG = "EIB"
GATEWAY = "https://erecruitment.eib.org/psc/hr/EIBJOBS/CAREERS/c/HRS_HRAM_FL.HRS_CG_SEARCH_FL.GBL"
SEARCH = GATEWAY + "?Page=HRS_APP_SCHJOB_FL&Action=U"
FEED = ("https://erecruitment.eib.org/PSIGW/HttpListeningConnector/feeds/RealtimeQueryFeed"
        "?FEED_ID=ADMN_BEI_HRS_JOB_POSTING_RSS_1&S=P")
# feed titles end in "(Entity: EIB - Job ID: 111985)"
TITLE_TAIL = re.compile(r"\s*\(Entity:[^()]*Job ID:\s*\d+\)\s*$")

_feed_lock = threading.Lock()
_feed_cache = {}


def _feed():
    """{opening id: {"url", "title", "description", "posted", "deadline", "entity"}}."""
    with _feed_lock:
        if "feed" not in _feed_cache:
            x = BeautifulSoup(get(FEED).content, "xml")
            out = {}
            for e in x.find_all("entry"):
                eid = e.find("id").get_text(strip=True) if e.find("id") else ""
                jid = eid.split("-")[0]
                if not jid.isdigit() or jid in out:
                    continue
                link = e.find("link", href=True)
                content = e.find("content").get_text() if e.find("content") else ""
                rows = {}
                for tr in BeautifulSoup(content, "lxml").select("tr"):
                    tds = tr.find_all("td")
                    if len(tds) == 2:
                        rows[tds[0].get_text(" ", strip=True).rstrip(":")] = \
                            " ".join(tds[1].get_text(" ").split())
                deadline = re.sub(r"^[A-Za-z]+\s+|(?<=\d)(st|nd|rd|th)\b", "",
                                  rows.get("Deadline", "")).strip()
                out[jid] = {"url": link["href"] if link else "",
                            "title": TITLE_TAIL.sub("", e.title.get_text(" ", strip=True)
                                                    if e.title else ""),
                            "description": content,
                            "posted": iso_date((e.published.get_text() if e.published else "")[:10]),
                            "deadline": iso_date(deadline),
                            "entity": rows.get("Entity", "")}
            _feed_cache["feed"] = out
        return _feed_cache["feed"]


def _search():
    """Rows of the search page as dicts (field name -> text)."""
    s = BeautifulSoup(get(SEARCH).text, "lxml")
    fields = {"title": "SCH_JOB_TITLE", "id": "HRS_APP_JBSCH_I_HRS_JOB_OPENING_ID",
              "location": "LOCATION", "entity": "HRS_BU_DESCR", "grade": "BEI_CAREER_WRK_DESCR",
              "category": "BEI_CAREER_WRK_BEI_HRS_JOBCATDESC", "posted": "SCH_OPENED",
              "closes": "HRS_CLS_DT_DESCR"}
    rows, n = [], 0
    while s.find(id="SCH_JOB_TITLE$%d" % n):
        row = {}
        for k, field in fields.items():
            el = s.find(id="%s$%d" % (field, n))
            row[k] = " ".join(el.get_text(" ").split()) if el is not None else ""
        rows.append(row)
        n += 1
    return rows


def _location(text):
    m = re.match(r"^[A-Z]{2}\s*-\s*(.+)$", text or "")
    return m.group(1) if m else (text or "")


def _unit(entity, category):
    return "EIF" if "fund" in (entity or "").lower() or entity == "EIF" else category


def fetch():
    feed, out, seen = _feed(), [], set()
    for row in _search():
        jid = row["id"]
        if not jid or jid in seen:
            continue
        seen.add(jid)
        f = feed.get(jid, {})
        out.append(job(ORG, jid, row["title"] or f.get("title", ""), f.get("url") or SEARCH,
                       location=_location(row["location"]),
                       grade=("Grade " + row["grade"]) if row["grade"] else "",
                       unit=_unit(row["entity"] or f.get("entity"), row["category"]),
                       posted=iso_date(row["posted"], dayfirst=True) or f.get("posted", ""),
                       deadline=iso_date(row["closes"], dayfirst=True),
                       description=f.get("description", "")))
    for jid, f in feed.items():  # openings the search page didn't show
        if jid in seen:
            continue
        seen.add(jid)
        out.append(job(ORG, jid, f["title"], f["url"] or SEARCH,
                       unit=_unit(f["entity"], ""), posted=f["posted"], deadline=f["deadline"],
                       description=f["description"]))
    return out


def describe(job):
    """Only reached for openings without a feed entry: the feed is the one public place with
    the text (the posting link needs the PostingSeq the search page doesn't show)."""
    f = _feed().get(job["id"].split(":")[-1], {})
    if not f.get("description"):
        raise ValueError("no feed entry for this opening")
    return f["description"]
