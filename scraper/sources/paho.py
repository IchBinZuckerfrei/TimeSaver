"""PAHO (Pan American Health Organization) - Workday career site
paho.wd5.myworkdayjobs.com/pahocareers.

The Workday list gives title, location and posting age only. Each posting's JSON (about a
dozen postings in all) adds the exact posting date and the description, whose header block
states "Grade:", "Organization:" and e.g. "Closing Date: January 19, 2027, 11:59 PM Eastern
Time" (country offices: "... Bolivia Time"); deadline_at is set when that line gives a time
and a zone listed in ZONES.
"""
import re
import time

from scraper.common import (TIMEOUT, WORKDAY_LOCK, Challenged, _hhmm, html_text, iso_date, job,
                            local_instant, session, workday)
from scraper.common import workday_describe as describe  # noqa: F401 (postings whose JSON failed)

ORG = "PAHO"
HOST = "paho.wd5.myworkdayjobs.com"
TENANT = "paho"
SITE = "pahocareers"
# "11:59 PM <name> Time": Washington HQ uses Eastern, country offices their own local time
ZONES = {"eastern": "America/New_York", "central": "America/Chicago",
         "mountain": "America/Denver", "pacific": "America/Los_Angeles",
         "argentina": "America/Argentina/Buenos_Aires", "bahamas": "America/Nassau",
         "barbados": "America/Barbados", "belize": "America/Belize", "bolivia": "America/La_Paz",
         "brasilia": "America/Sao_Paulo", "brazil": "America/Sao_Paulo",
         "chile": "America/Santiago", "colombia": "America/Bogota",
         "costa rica": "America/Costa_Rica", "cuba": "America/Havana",
         "dominican republic": "America/Santo_Domingo", "ecuador": "America/Guayaquil",
         "el salvador": "America/El_Salvador", "guatemala": "America/Guatemala",
         "guyana": "America/Guyana", "haiti": "America/Port-au-Prince",
         "honduras": "America/Tegucigalpa", "jamaica": "America/Jamaica",
         "mexico": "America/Mexico_City", "nicaragua": "America/Managua",
         "panama": "America/Panama", "paraguay": "America/Asuncion", "peru": "America/Lima",
         "suriname": "America/Paramaribo", "trinidad and tobago": "America/Port_of_Spain",
         "uruguay": "America/Montevideo", "venezuela": "America/Caracas"}


def _info(url):
    """Workday posting JSON (jobPostingInfo) for a list URL https://<host>/en-US/<site>/job/..."""
    path = url.split("/" + SITE, 1)[1]
    with WORKDAY_LOCK:
        time.sleep(2)  # Workday answers bursts with HTTP 429
        r = session.get("https://%s/wday/cxs/%s/%s%s" % (HOST, TENANT, SITE, path),
                        timeout=TIMEOUT)
    r.raise_for_status()
    return r.json().get("jobPostingInfo") or {}


def _field(lines, *labels):
    """Value after the first 'Label:' line (same line or the next one). Some postings are in
    Spanish ("Grado:", "Fecha de cierre:"), so callers pass both labels."""
    for i, line in enumerate(lines):
        for label in labels:
            if line.lower().startswith(label.lower()):
                rest = line[len(label):].strip(" :")
                return rest or (lines[i + 1] if i + 1 < len(lines) else "")
    return ""


def _closing(text):
    """'January 19, 2027, 11:59 PM Eastern Time' -> (date, deadline_at or '')."""
    day = iso_date(text)
    hhmm = _hhmm(text)
    m = re.search(r"\d:\d{2}\s*[AP]\.?M\.?\s+(.+?)\s+(?:Standard\s+)?Time\b", text or "", re.I)
    tz = ZONES.get(m.group(1).lower().strip()) if m else ""
    return day, (local_instant(day, hhmm, tz) if day and hhmm and tz else "")


def fetch():
    out = []
    for j in workday(ORG, HOST, TENANT, SITE):
        try:
            info = _info(j["url"])
        except Challenged:  # bot challenge: fail the source, it keeps its last postings
            raise
        except Exception:
            info = {}  # keep the listing without details
        desc = info.get("jobDescription") or ""
        lines = html_text(desc).splitlines()
        grade = _field(lines, "Grade:", "Grado:")
        if not grade or grade.lower() in ("n/a", "na", "not applicable"):
            kind = (_field(lines, "Contractual Agreement:", "Tipo de contrato:") + " "
                    + j["title"]).lower()
            grade = ("Consultant" if "consult" in kind else
                     "Intern" if "intern" in kind or "pasant" in kind else "")
        deadline, at = _closing(_field(lines, "Closing Date:", "Fecha de cierre:"))
        j.update(grade=grade, unit=_field(lines, "Organization:", "Organización:"),
                 posted=info.get("startDate") or j["posted"],
                 deadline=deadline or j["deadline"], deadline_at=at or j["deadline_at"])
        if desc:
            j["description"] = desc
        out.append(j)
    return out
