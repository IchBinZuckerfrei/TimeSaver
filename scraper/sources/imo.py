"""IMO vacancy portal (recruit.imo.org, Angular SPA backed by a public JSON API).

IMO's careers pages state consultancies are also advertised on this portal.
The list response already carries the full vacancy text, one HTML field per section.
"""
import re

from scraper.common import TIMEOUT, iso_date, job, session

ORG = "IMO"
API = "https://recruit.imo.org/api/CurrentJobVacancies"


def _grade(v):
    c = (v.get("classification") or "").strip()
    if c and c.upper() not in ("N/A", "NA"):
        m = re.match(r"^([A-Z]+)[.\s-]*(\d+)$", c.upper())
        return f"{m.group(1)}-{m.group(2)}" if m else c
    title = v.get("title") or ""
    if "roster" in title.lower():
        return "Roster"
    return v.get("contractType") or v.get("role") or ""


def _date(v, key, fallback_key):
    d = iso_date(v.get(key) or "", formats=("%d/%m/%Y",))
    if not d:
        raw = v.get(fallback_key) or ""
        if raw and not raw.startswith("0001"):
            d = raw[:10]
    return d


_SECTIONS = (("purposeforthepost", "Purpose of the post"),
             ("maindutiesandresponsibilities", "Main duties and responsibilities"),
             ("requiredcompetencies", "Required competencies"),
             ("professionalexperience", "Professional experience"),
             ("education", "Education"),
             ("languageskills", "Language skills"),
             ("otherskills", "Other skills"),
             ("contractInformation", "Contract information"))


def _description(v):
    parts = [f"<h3>{head}</h3>{v[key]}" for key, head in _SECTIONS
             if isinstance(v.get(key), str) and v[key].strip()]
    if not any(k == "maindutiesandresponsibilities" and v.get(k) for k, _ in _SECTIONS) \
            and v.get("jobDescription"):
        parts.insert(0, v["jobDescription"])
    return "\n".join(parts)


def fetch():
    r = session.get(API, timeout=TIMEOUT)
    r.raise_for_status()
    out = []
    for v in r.json():
        vid = v.get("jobVacancyId")
        ref = v.get("vacancyReference") or v.get("vacancyannouncement") or ""
        title = v.get("title") or ""
        out.append(job(
            ORG, str(vid), title,
            f"https://recruit.imo.org/vacancies/{vid}",
            grade=_grade(v),
            unit=(v.get("location") or "").title(),  # 'location' holds the division
            posted=_date(v, "dateofissue", ""),
            deadline=_date(v, "deadlineforapplications", "jobCloseDateExternal"),
            description=_description(v)))
    return out
