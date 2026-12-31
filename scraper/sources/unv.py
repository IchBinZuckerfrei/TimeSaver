"""UN Volunteers (UNV) assignments from the Unified Volunteer Platform (app.unv.org).

The platform's opportunity search is a public JSON API (the same calls its /opportunities page makes
for a guest): POST /api/doa/doa/SearchDoaAsyncByAzureCognitive with {"take", "skip"} lists every
assignment in recruitment, GET /api/doa/doa/<id> gives one assignment in full. Only onsite
assignments are kept (`isOnsite`; the user's rule of 2026-12-31: 「unv只要onsite的」), online
volunteering tasks are not. National UN Volunteer assignments ("Candidate must be a national, legal
resident or hold refugee status in the country of assignment") get a grade starting "National", so
run.nationals_only() leaves them out unless they are in China. The closing date (`sourcingEndDate`)
comes without a time or zone, so only the date is kept.
"""
from scraper.common import TIMEOUT, duration_zh, job, session

ORG = "UNV"
API = "https://app.unv.org/api/doa/doa"
PAGE = 100


def _label(x, key="shortDescription"):
    return ((x or {}).get(key) or (x or {}).get("label") or "").strip() if isinstance(x, dict) else ""


def fetch():
    out, skip, total = [], 0, None
    while total is None or skip < total:
        r = session.post(API + "/SearchDoaAsyncByAzureCognitive", json={"take": PAGE, "skip": skip},
                         headers={"Accept": "application/json"}, timeout=TIMEOUT)
        r.raise_for_status()
        value = r.json()["value"]
        total = value["total"]
        rows = value["result"] or []
        if not rows:
            break
        for a in rows:
            if not a.get("isOnsite"):
                continue
            kind = _label(a.get("volunteerType"))  # National / International
            category = _label(a.get("categoryName"))  # Specialist / Expert / Associate / Community / Youth …
            grade = f"{kind} UN Volunteer" + (f" ({category})" if category else "") if kind else ""
            country = _label((a.get("country") or {}))
            places = [d.get("label") or "" for d in a.get("dutyStations") or [] if d.get("label")]
            location = "; ".join(f"{p}, {country}" if country and country not in p else p for p in places) or country
            days = a.get("duration") or 0
            out.append(job(ORG, str(a["id"]), a.get("name") or "",
                           f"https://app.unv.org/opportunities/{a['id']}",
                           location=location, grade=grade,
                           unit=((a.get("hostEntity") or {}).get("name") or "").strip(),
                           posted=(a.get("publishDate") or "")[:10],
                           deadline=(a.get("sourcingEndDate") or "")[:10],
                           duration=duration_zh(f"{days} days") if days else ""))
        skip += len(rows)
    return out


def describe(j: dict) -> str:
    r = session.get(f"{API}/{j['id'].split(':', 1)[1]}", headers={"Accept": "application/json"},
                    timeout=TIMEOUT)
    r.raise_for_status()
    v = r.json()["value"]
    category = (v.get("volunteersCategoryDetails") or {}).get("volunteersCategory") or {}
    eligibility = [c.get("label") or "" for c in category.get("children") or []]
    languages = [f"{_label(x.get('language'))} ({_label(x.get('level'))}, "
                 f"{'required' if x.get('isRequired') else 'desirable'})" for x in v.get("languages") or []]
    parts = [
        ("Assignment", f"{v.get('name') or ''}; host: {((v.get('hostEntity') or {}).get('name') or '')}; "
                       f"duration {v.get('duration') or ''} days, from {(v.get('startDate') or '')[:10]}"),
        ("Eligibility", "\n".join(e for e in eligibility if e)),
        ("Context", v.get("context") or ""),
        ("Tasks", v.get("taskDescription") or ""),
        ("Required degree", _label(v.get("requiredEducation")) + " " + (v.get("specializationArea") or "")),
        ("Required experience", v.get("requiredSkillExperience") or ""),
        ("Languages", "; ".join(languages)),
        ("Competencies", v.get("competency") or ""),
    ]
    return "\n\n".join(f"{h}:\n{t.strip()}" for h, t in parts if t and t.strip())
