"""CGIAR research centers - one module over each center's own job board (there is no
CGIAR-wide ATS; cgiar.org/careers only mirrors the Workable and Zoho boards of seven centers).

Boards (id prefix -> source):
  so, cimmyt, iita, iwmi, icarda, worldfish  Workable widget API (common.workable), with
                                             descriptions; no closing date
  ifpri      Taleo Business Edition search page phf.tbe.taleo.net (org=IFPRI, cws=43);
             posting pages are server-rendered
  irri       Lumesse TalentLink syndication (emea3.recruitmentplatform.com) that irri.org/jobs
             embeds: a script whose document.write() carries the HTML table (title, location,
             appointment category, closing date); the description is another component
  ilri       Simplicant (ilri.simplicant.com); type, closing date (when stated) and description
             are on each posting page, which is fetched (a handful of postings)
  icrisat    CrescoWorks career portal JSON (careers.icrisat.org/cp/requirement/searchfilter),
             with descriptions; no closing date
  cifor      Landscape Alliance (operating name of CIFOR-ICRAF since 2026) work-with-us page,
             server-rendered cards with category, unit and closing date
  cip        Zoho Recruit portal cgiar.zohorecruit.com/jobs/CIP-Jobs (the job list is JSON in a
             hidden input, with descriptions; the default "Careers" portal also lists stale
             2024-25 postings, so it is not used)
  africarice vacancies.africarice.org (Laravel/Inertia; the list is the page's data-page JSON);
             the announcement is a PDF only, so there is no description text

Centers recruit for one another (ILRI for IITA, CIP for CIMMYT/WorldFish/Landscape Alliance,
AfricaRice for ILRI, ...). unit is the center that owns the job: the board's center/department
field when it names a center, else "on behalf of <center>" at the start of the description,
else the board's own center. A job posted on several boards is kept once (same owning center
and title once reference codes, recruitment notes, center names and its location words are
removed), preferring a board that returned a description; identical titles on one board are
separate postings.

Marked "standing" (kept; the user's rule of 2026-12-27): standing calls (spontaneous applications, expressions of interest, general calls,
rosters, talent pools, a bare "<Center> Internship" entry; English/Spanish/French wording). Postings whose
stated closing date has passed stay for run.closed_long_ago (gone 7 days later, as on every source);
fetch() prints how many of each. A board that fails
prints a warning and is skipped; fetch() raises only if every board fails.
Alliance of Bioversity International and CIAT is not covered (its careers page is behind a
Cloudflare challenge); a few of its jobs appear through ILRI's board.
"""
import base64
import html
import json
import re
from datetime import datetime, timezone
from urllib.parse import parse_qs, urljoin, urlparse
from zoneinfo import ZoneInfo

from scraper.common import (get, html_text, iso_date, job, page_describe, pdf_text, pmap, soup,
                            text, workable)

ORG = "CGIAR"
# The user's rule (2026-12-27): an IWMI closing date with no stated time zone is read in IST (India
# Standard Time, UTC+5:30, as at IWMI's Colombo HQ); run.zone_deadline sets deadline_at to 23:59 there.
DEADLINE_TZ = {"IWMI": "Asia/Kolkata"}

# code -> (display name, pattern naming the center)
CENTERS = {
    "so": ("CGIAR System Organization", r"CGIAR System Organi[sz]ation"),
    "cimmyt": ("CIMMYT", r"CIMMYT|International Maize and Wheat"),
    "iita": ("IITA", r"IITA|International Institute of Tropical Agriculture"),
    "iwmi": ("IWMI", r"IWMI|International Water Management"),
    "icarda": ("ICARDA", r"ICARDA"),
    "worldfish": ("WorldFish", r"World ?Fish"),
    "ifpri": ("IFPRI", r"IFPRI|International Food Policy Research"),
    "irri": ("IRRI", r"IRRI|International Rice Research"),
    "ilri": ("ILRI", r"ILRI|International Livestock Research"),
    "icrisat": ("ICRISAT", r"ICRISAT"),
    "cifor": ("CIFOR-ICRAF (Landscape Alliance)", r"Landscape Alliance|CIFOR|ICRAF|World Agroforestry"),
    "cip": ("CIP", r"CIP|International Potato Cent"),
    "africarice": ("AfricaRice", r"Africa ?Rice"),
    "alliance": ("Alliance Bioversity-CIAT", r"Alliance of B(?:ioversity|I)\b|Bioversity|CIAT"),
}
NAMES = re.compile(r"(?i)\b(?:%s)\b" % "|".join("(?P<%s>%s)" % (c, p) for c, (_, p) in CENTERS.items()))
BEHALF = re.compile(r"(?i)\b(?:on behalf of|en nombre de(?:l| la)?|au nom de)\s+(?:the |la |l')?(.{0,100})")
STANDING = re.compile(
    r"(?i)\b(spontaneous|expressions?\s+of\s+interest|EOI|general\s+call|talent\s+pool|roster|"
    r"open\s+application|general\s+application|bolsa\s+de\s+talento|postulaci[oó]n\s+general|"
    r"convocatoria\s+(?:general|abierta)|manifestaci[oó]n\s+de\s+inter[eé]s|"
    r"candidature\s+spontan[ée]e|manifestation\s+d.int[ée]r[êe]t)\b"
    # a bare '<Center> Internship(s) (Program)' entry is a standing internship call
    r"|^\s*(?:\S+\s+)?internships?(?:\s+program(?:me)?)?\s*$")

WORKABLE = (("so", "cgiar"), ("cimmyt", "cimmyt-1"), ("iita", "iita"),
            ("iwmi", "international-water-management-institute"), ("icarda", "icarda"),
            ("worldfish", "worldfish"))
TBE = "https://phf.tbe.taleo.net/phf04/ats/careers/v2/"
TL_ID = "Q7LFK026203F3VBQB79QWQWAS"
TL_JS = "https://emea3.recruitmentplatform.com/syndicated/lay/jsoutputinitrapido.cfm"
TL_PAGE = "https://www.irri.org/talentlink/details.html"
SIMPLICANT = "https://ilri.simplicant.com"
CRESCO = "https://careers.icrisat.org/cp/"
LANDSCAPE = "https://www.landscapealliance.org/about/work-with-us/"
ZOHO = "https://cgiar.zohorecruit.com/jobs/CIP-Jobs"
AFRICARICE = "https://vacancies.africarice.org/"


def _named(*texts):
    """Code of the first center a field names (e.g. department 'IITA'), else ''."""
    for t in texts:
        m = NAMES.search(t or "")
        if m:
            return m.lastgroup
    return ""


def _behalf(description):
    """Center in 'on behalf of <center>' near the start of a description, else ''."""
    m = BEHALF.search(html_text(description)[:800] if "<" in (description or "") else
                      (description or "")[:800])
    if not m:
        return ""
    n = NAMES.match(m.group(1).strip())
    return n.lastgroup if n else ""


def _cj(code, raw_id, title, url, owner="", **kw):
    """job() with a board-prefixed id; owner: code of the center a board field names, or ''."""
    j = job(ORG, "%s-%s" % (code, raw_id), title, url, **kw)
    j["_owner"] = owner
    return j


# ---- boards ----

def _workable():
    out = []
    for code, account in WORKABLE:
        try:
            jobs = workable(ORG, account)
        except Exception as e:
            print("CGIAR: %s board (Workable %s) failed: %s" % (CENTERS[code][0], account, e))
            continue
        for j in jobs:
            j["id"] = "%s:%s-%s" % (ORG, code, j["id"].split(":", 1)[1])
            j["_owner"] = _named(j.get("unit"))  # department naming another center
            out.append(j)
    if not out:
        raise RuntimeError("every Workable board failed")
    return out


def _ifpri():
    s = soup(get(TBE + "searchResults", params={"org": "IFPRI", "cws": "43"}).text)
    out = []
    for info in s.select(".oracletaleocwsv2-accordion-head-info"):
        a = info.select_one("h4 a[href*='rid=']")
        if not a:
            continue
        rid = parse_qs(urlparse(a["href"]).query).get("rid", [""])[0]
        cols = [text(d) for d in info.find_all("div", recursive=False)]
        cols += [""] * (3 - len(cols))  # location, position code, application deadline
        out.append(_cj("ifpri", rid, text(a), a["href"], location=cols[0],
                       deadline=iso_date(cols[2])))
    return out


def _talentlink_html(component, **params):
    """HTML that a TalentLink syndication script writes with document.write()."""
    q = dict({"ID": TL_ID, "LG": "EN", "mask": "irriext", "mtbrwchk": "nok", "browserchk": "no",
              "page1": "index.html", "component": component, "rapido": "false"}, **params)
    js = get(TL_JS, params=q).text
    parts = re.findall(r'document\.write\("((?:[^"\\]|\\.)*)"\)', js)
    return "".join(json.loads('"%s"' % p) for p in parts)


def _irri():
    out, seen, page, total = [], set(), 1, None
    while total is None or len(out) < total:
        h = _talentlink_html("lay9999_lst400a", Resultsperpage="100", pagenum=str(page))
        s = soup(h)
        if total is None:
            m = re.search(r"criteria:\s*(\d+)", text(s.select_one(".Lst-CountLabel")))
            total = int(m.group(1)) if m else 0
        rows = [tr for tr in s.select("tr") if tr.select_one("a[href*='nPostingTargetID']")]
        new = 0
        for tr in rows:
            a = tr.select_one("a[href*='nPostingTargetID']")
            q = parse_qs(urlparse(a["href"]).query)
            pid, tid = q.get("nPostingID", [""])[0], q.get("nPostingTargetID", [""])[0]
            if tid in seen:
                continue
            seen.add(tid)
            new += 1
            tds = tr.find_all("td")
            cell = lambda i: text(tds[i]) if len(tds) > i else ""  # noqa: E731
            out.append(_cj("irri", tid, text(a),
                           "%s?id=%s&nPostingID=%s&nPostingTargetID=%s&mask=irriext&lg=EN"
                           % (TL_PAGE, TL_ID, pid, tid),
                           location=cell(1), grade=cell(2), deadline=iso_date(cell(3))))
        if not new:
            break
        page += 1
    return out


def _irri_describe(j):
    q = parse_qs(urlparse(j["url"]).query)
    return _talentlink_html("lay9999_jdesc100a", page1="details.html",
                            nPostingID=q.get("nPostingID", [""])[0],
                            nPostingTargetID=q.get("nPostingTargetID", [""])[0])


def _ilri():
    s = soup(get(SIMPLICANT + "/").text)
    heads, order, dept = {}, [], ""
    for el in s.select("h2.heading, a.list-group-item[href*='/jobs/']"):
        if el.name == "h2":
            dept = "" if "heading-featured" in (el.get("class") or []) else text(el)
            continue
        m = re.search(r"/jobs/(\d+)-", el["href"])
        if not m:
            continue
        jid = m.group(1)
        if jid not in heads:
            order.append((jid, urljoin(SIMPLICANT + "/", el["href"]), text(el.select_one(".job-title")),
                          text(el.select_one(".job-subtitle"))))
            heads[jid] = ""
        heads[jid] = heads[jid] or dept

    def detail(url):
        try:
            d = soup(get(url).text)
        except Exception:
            return {}
        f = {li.select_one("[title]")["title"]: text(li) for li in d.select("ul.list-job-specifics li")
             if li.select_one("[title]")}
        body = d.select_one(".job-details")
        f["description"] = body.decode_contents() if body else ""
        return f

    out = []
    for (jid, url, title, loc), d in zip(order, pmap(lambda o: detail(o[1]), order, workers=4)):
        dept = d.get("Department") or heads[jid]
        out.append(_cj("ilri", jid, title, url, owner=_named(dept, title),
                       location=d.get("Location") or loc, grade=d.get("Type", ""),
                       deadline=iso_date(d.get("Closing Date", "")),
                       description=d.get("description", "")))
    return out


def _icrisat():
    out, page, pages = [], 0, 1
    while page < pages:
        r = get(CRESCO + "requirement/searchfilter", params={
            "page": page, "size": 100, "sort": "id,desc", "orgid": 1,
            "tenantid": "ICRISAT-Tenant-1"})
        d = r.json()
        pages = d.get("totalPages") or 0
        for q in d.get("content") or []:  # 'assignedto' (recruiter e-mail) is not kept
            posted = ""
            try:
                posted = datetime.fromtimestamp(int(q["publisheddt"]) / 1000, ZoneInfo("Asia/Kolkata"))
                posted = posted.strftime("%Y-%m-%d")
            except (KeyError, TypeError, ValueError):
                posted = ""
            rid = str(q["id"])
            out.append(_cj("icrisat", rid, q.get("title") or q.get("designation") or "",
                           "https://careers.icrisat.org/careers/jobs?id=%s&view=careers"
                           % base64.b64encode(rid.encode()).decode(),
                           location=q.get("location") or "", grade=q.get("emptype") or "",
                           posted=posted,
                           description="\n".join(x for x in (q.get("reqpurpose"),
                                                             q.get("keyresponsibilities")) if x)))
        page += 1
    return out


def _cifor():
    s = soup(get(LANDSCAPE).text)
    out = []
    for w in s.select(".wpe-career-item-wrapper"):
        a = w.select_one("a[href*='/career/']")
        m = re.search(r"/career/(\d+)/", a["href"]) if a else None
        if not m:
            continue
        ps = [text(p) for p in w.select("p")]
        loc = ps[0] if ps else ", ".join(x for x in (w.get("data-duty-station"), w.get("data-country")) if x)
        meta = [x.strip() for x in (ps[1] if len(ps) > 1 else "").split("·")]
        closes = re.search(r"(?i)closes\s+(.+)", meta[-1]) if meta else None
        dept = meta[0] if len(meta) > 1 else w.get("data-department", "")
        out.append(_cj("cifor", m.group(1), text(w.select_one("h3")), a["href"],
                       owner=_named(dept, w.get("data-department")),
                       location=loc, grade=w.get("data-job-category") or (meta[1] if len(meta) > 2 else ""),
                       deadline=iso_date(closes.group(1)) if closes else ""))
    return out


def _cip():
    page = get(ZOHO).text
    m = re.search(r'<input[^>]*value="([^"]*)"[^>]*id="jobs"', page)
    if not m:
        raise RuntimeError("Zoho job list not found")
    out = []
    for q in json.loads(html.unescape(m.group(1))):
        if str(q.get("Publish", "true")).lower() == "false":
            continue
        city, state, country = (q.get(k) or "" for k in ("City", "State", "Country"))
        loc = ", ".join(x for x in (city, state if state != city else "", country) if x)
        if str(q.get("Remote_Job")).lower() == "true":
            loc = (loc + " (remote)").strip()
        desc = q.get("Job_Description") or ""
        out.append(_cj("cip", q["id"], q.get("Posting_Title") or q.get("Job_Opening_Name") or "",
                       "%s/%s" % (ZOHO, q["id"]),
                       location=loc, grade=q.get("Job_Type") or "",
                       posted=iso_date(q.get("Date_Opened") or ""), description=desc))
    return out


def _africarice():
    page = get(AFRICARICE).text
    m = re.search(r'data-page="([^"]*)"', page)
    if not m:
        raise RuntimeError("AfricaRice page data not found")
    data = json.loads(html.unescape(m.group(1)))
    out = []
    for p in ((data.get("props") or {}).get("publications") or {}).get("data") or []:
        if p.get("is_closed"):
            continue
        q = p.get("job") or {}
        city = q.get("city_duty_station") or ""
        city = city.title() if city.isupper() else city
        files = p.get("files") or []
        url = urljoin(AFRICARICE, files[0]["url"]) if files and files[0].get("url") else AFRICARICE
        out.append(_cj("africarice", p["uuid"], q.get("position_title") or "", url,
                       owner=_named(q.get("center")),
                       location=", ".join(x for x in (city, q.get("country_duty_station")) if x),
                       grade=q.get("grade_type") or "",
                       posted=iso_date(p.get("published_at") or ""),
                       deadline=iso_date(p.get("expires_at") or "")))
    return out


BOARDS = (("Workable centers", _workable), ("IFPRI", _ifpri), ("IRRI", _irri), ("ILRI", _ilri),
          ("ICRISAT", _icrisat), ("CIFOR-ICRAF", _cifor), ("CIP", _cip),
          ("AfricaRice", _africarice))


FILLER = re.compile(r"(?i)\((?:[^)]*\d[^)]*|[^)]*(?:locally|local national|nationally|"
                    r"internationally|recruited|re-?advertis|part[- ]time|full[- ]time|"
                    r"position|internal|external)[^)]*)\)")


def _norm(title, location=""):
    """Title for matching cross-posts: without reference codes ('K26378', '(N-26-49)'),
    recruitment notes ('(Locally Recruited)'), center names ('– CIMMYT') and the words of the
    job's own location ('– Kenya –')."""
    t = FILLER.sub(" ", title or "")
    t = re.sub(r"\s:\s.*$", " ", t)  # 'Title : N-26-49'
    t = NAMES.sub(" ", t)
    t = re.sub(r"\S*\d\S*", " ", t.lower())
    words = _words(location)
    return " ".join(w for w in re.findall(r"[^\W\d_]+", t) if w not in words)


def _board(j):
    return j["id"].split(":", 1)[1].split("-", 1)[0]


def _words(text):
    return set(re.findall(r"[^\W\d_]+", (text or "").lower()))


def fetch():
    def run(board):
        name, fn = board
        try:
            return fn(), None
        except Exception as e:
            print("CGIAR: %s board failed: %s: %s" % (name, type(e).__name__, str(e)[:200]))
            return [], e

    results = pmap(run, BOARDS, workers=4)
    if all(err is not None for _, err in results):
        raise RuntimeError("every CGIAR board failed")

    today = datetime.now(timezone.utc).strftime("%Y-%m-%d")
    standing = past = dups = 0
    kept, best = [], {}  # best: (owner, normalized title) -> indexes in kept
    for jobs, _ in results:
        for j in jobs:
            if STANDING.search(j["title"]):  # kept, marked (the user's rule: run.standing_deadline)
                standing += 1
                j["standing"] = True
            if j["deadline"] and j["deadline"] < today:
                past += 1  # left to run.closed_long_ago (7 days, like every source); the site hides it meanwhile
            board = _board(j)
            owner = j.pop("_owner") or _behalf(j.get("description")) or board
            j["unit"] = CENTERS[owner][0]
            key = (owner, _norm(j["title"], j["location"]))
            rank = (bool(j.get("description")), board == owner)
            # the same title on the same board is a separate posting (e.g. one per site); only
            # a match on another board is a cross-posting: take the one whose location agrees
            others = [i for i in best.get(key, []) if _board(kept[i][1]) != board]
            if others:
                dups += 1
                here = _words(j["location"])
                i = max(others, key=lambda i: len(here & _words(kept[i][1]["location"])))
                if rank > kept[i][0]:
                    kept[i] = (rank, j)  # the better copy takes its place
                continue
            best.setdefault(key, []).append(len(kept))
            kept.append((rank, j))
    print("CGIAR: %d standing calls/EOIs (kept), %d past deadline, %d cross-posted duplicates"
          % (standing, past, dups))
    return [j for _, j in kept]


def describe(j):
    """Description for jobs whose board did not return one with the list."""
    board = _board(j)
    if board == "irri":
        return _irri_describe(j)
    if board == "africarice":
        return pdf_text(j["url"]) if j["url"] != AFRICARICE else ""  # the announcement PDF
    if board in ("cifor", "ifpri"):
        s = soup(get(j["url"]).text)
        return html_text(str(s.find("main") or s))
    return page_describe(j)
