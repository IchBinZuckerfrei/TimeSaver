"""UNICEF - jobs.unicef.org. Search pages (5 cards each) carry location / category /
closing date, but CloudFront WAF starts answering 202 challenges after a burst of
requests. The sitemap lists every open posting, so anything the search pages could
not deliver is still added (title and grade derived from the URL slug; the slug keeps
the duty station, so it stays searchable).

Cards show the closing time with its zone, e.g. "Closing at: 19 Dec 2026 - 23:55 +12",
"21 Dec 2026 - 23:55 CET" or "... -05"; numeric offsets are used as-is, abbreviations
are resolved through the tz database (only when they denote a single UTC offset on
that date, so ambiguous ones like CST/IST get no deadline_at)."""
import re
import threading
import time
import zoneinfo
from datetime import datetime, timedelta, timezone
from functools import lru_cache

from scraper.common import Later, session, job, iso_date, soup, text, html_text, TIMEOUT

ORG = "UNICEF"
SITE = "https://jobs.unicef.org"
# describe(): the WAF (AWS, 202 + x-amzn-waf-action) blocks this IP for about 15 minutes after a few
# requests: on 2026-12-24, at one posting page a minute, it let exactly 6 through each time, then
# refused (the search pages get about 8 deep at 1 a second). So posting pages are read 2 minutes
# apart, a capped number per run; the rest wait for the next run (common.Later: no try counted).
PAUSE = 120            # seconds between posting-page requests
MAX_PAGES = 15         # posting pages per run (30 minutes)
_LOCK = threading.Lock()
_state = {"last": 0.0, "pages": 0, "refused": False}

_GRADE_PATTERNS = [
    (r"\b(p|d)[ -]?([1-7])\b", lambda m: "%s-%s" % (m.group(1).upper(), m.group(2))),
    (r"\bno[ -]?([1-4abcd])\b", lambda m: "NO-%s" % m.group(1).upper()),
    (r"\bg[ -]?([1-7])\b", lambda m: "G-%s" % m.group(1)),
    (r"\bgs[ -]?([1-7])\b", lambda m: "G-%s" % m.group(1)),
    (r"\b(consultant|consultancy|consultoria|consultor|consultance)\b", lambda m: "Consultant"),
    (r"\b(intern|internship|stage|pasantia)\b", lambda m: "Intern"),
]

_UPPER = {"wash", "unicef", "ft", "ta", "hiv", "aids", "gbv", "sbc", "ict", "hr",
          "esar", "wcar", "lacr", "mena", "eapr", "rosa", "ecaro", "apr", "o/p", "op",
          "un", "ngo", "pseah", "ecd", "rmi", "sop", "dpc", "gpd", "f2f", "aap"}


def _grade(words):
    text = " ".join(words)
    for pat, fmt in _GRADE_PATTERNS:
        m = re.search(pat, text)
        if m:
            return fmt(m)
    return ""


def _title(slug):
    words = slug.split("-")
    # re-join grade tokens split by slugging: "p 3" -> "P-3", "no 2" -> "NO-2"
    text = " ".join(w.upper() if w in _UPPER else w for w in words)
    text = re.sub(r"\b(p|d|g|no) ([1-7abcd])\b", lambda m: "%s-%s" % (m.group(1).upper(), m.group(2).upper()), text)
    return text[:1].upper() + text[1:]


@lru_cache(maxsize=None)
def _abbr_offsets(date):
    """{'CET': {+1h}, 'EAT': {+3h}, ...}: tz abbreviations in use at noon UTC on `date`."""
    noon = datetime.strptime(date, "%Y-%m-%d").replace(hour=12, tzinfo=timezone.utc)
    out = {}
    for name in zoneinfo.available_timezones():
        try:
            local = noon.astimezone(zoneinfo.ZoneInfo(name))
        except Exception:
            continue
        abbr = local.tzname() or ""
        if abbr.isalpha():
            out.setdefault(abbr.upper(), set()).add(local.utcoffset())
    out.setdefault("UTC", {timedelta(0)})
    return out


def _closing_at(closing):
    """'19 Dec 2026 - 23:55 +12' -> ('2026-12-19', '2026-12-19T23:55:00+12:00')."""
    date = iso_date(closing.split(" - ")[0])
    m = re.search(r"-\s*(\d{1,2}):(\d{2})\s+([+-]\d{2}(?::?\d{2})?|[A-Za-z]{2,5})\s*$", closing)
    if not date or not m:
        return date, ""
    zone = m.group(3)
    if zone[0] in "+-":
        digits = zone[1:].replace(":", "")
        off = timedelta(hours=int(digits[:2]), minutes=int(digits[2:] or 0))
        off = -off if zone[0] == "-" else off
    else:
        offs = _abbr_offsets(date).get(zone.upper(), set())
        if len(offs) != 1:
            return date, ""
        off = next(iter(offs))
    dt = datetime.strptime("%s %s:%s" % (date, m.group(1), m.group(2)), "%Y-%m-%d %H:%M")
    return date, dt.replace(tzinfo=timezone(off)).isoformat(timespec="seconds")


def _page(n):
    for wait in (0, 8, 20):
        time.sleep(wait or 1.0)
        r = session.get(SITE + "/jobs/search", params={"page": n}, timeout=TIMEOUT)
        if r.status_code == 200:
            return r.text
        if r.status_code != 202:  # 202 = WAF challenge
            r.raise_for_status()
    return None


def _slug(url):
    return url.rstrip("/").rsplit("/", 1)[-1]


def describe(j):
    """The posting page's text, read one at a time PAUSE apart (details.py asks 8 at a time; such a
    burst used to leave most UNICEF postings with "no description"). Once the WAF answers 202, or
    MAX_PAGES have been read, every later call raises Later for the rest of the run."""
    with _LOCK:
        if _state["refused"] or _state["pages"] >= MAX_PAGES:
            raise Later("UNICEF: posting pages left for the next run")
        time.sleep(max(0.0, PAUSE - (time.monotonic() - _state["last"])))
        r = session.get(j["url"], timeout=TIMEOUT)
        _state["last"] = time.monotonic()
        _state["pages"] += 1
        if r.status_code == 202:  # WAF challenge: this IP is blocked for a while
            _state["refused"] = True
            raise Later("UNICEF: posting page answered 202 (WAF challenge)")
        r.raise_for_status()
        return html_text(r.text)


def fetch():
    out, seen = [], set()
    for n in range(1, 120):
        html = _page(n)
        if html is None:
            break
        cards = soup(html).select("article.job-search-results-card-col")
        new = 0
        for c in cards:
            a = c.select_one(".job-search-results-card-title a[href]")
            if not a or _slug(a["href"]) in seen:
                continue
            seen.add(_slug(a["href"]))
            new += 1
            cats = [text(x) for x in c.select(".job-component-category span")]
            closing = text(c.select_one(".job-component-closing-at span"))
            deadline, deadline_at = _closing_at(re.sub(r"^Closing at:\s*", "", closing))
            out.append(job(ORG, _slug(a["href"]), re.sub(r",?\s*#\s*\d+\s*$", "", text(a)),
                           a["href"], location=text(c.select_one(".job-component-location span")),
                           unit=", ".join(cats[:3]), deadline=deadline,
                           deadline_at=deadline_at))
        if not cards or not new:
            break

    r = session.get(SITE + "/sitemap.xml", timeout=TIMEOUT)
    r.raise_for_status()
    for loc in re.findall(r"<loc>(%s/jobs/[^<]+)</loc>" % re.escape(SITE), r.text):
        slug = _slug(loc)
        if slug in seen or slug == "search":
            continue
        seen.add(slug)
        out.append(job(ORG, slug, _title(slug), loc, grade=_grade(slug.split("-"))))
    if not out:
        raise RuntimeError("no UNICEF jobs found")
    return out
