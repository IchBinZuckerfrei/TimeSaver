"""IBM - the JSON search behind ibm.com/careers/search (POST www-api.ibm.com/search/api/v2,
appId "careers", scope careers2; no key). ~5,000 openings, read 100 a request. The API only returns
a whitelisted set of fields: title, url, posting date (dcdate), a ~300-character description snippet,
category (field_keyword_08 -> unit), work mode, level and location (field_keyword_19).
The posting pages (careers.ibm.com/careers/JobDetail) answer a script with an empty HTTP 202
challenge, which is not worked around, so the snippet is the only description."""
import re

from scraper.boards import roles
from scraper.common import iso_date, job, session, TIMEOUT

ORG = "IBM"
API = "https://www-api.ibm.com/search/api/v2"
PER_PAGE = 100
FIELDS = ["title", "url", "description", "language", "dcdate", "field_keyword_08",
          "field_keyword_17", "field_keyword_18", "field_keyword_19"]


def fetch():
    out, seen, offset, total = [], set(), 0, None
    while total is None or offset < total:
        body = {"appId": "careers", "scopes": ["careers2"], "query": {"bool": {"must": []}},
                "size": PER_PAGE, "from": offset,
                "sort": [{"dcdate": "desc"}, {"field_keyword_05": "asc"}],
                "lang": "zz", "localeSelector": {}, "sm": {"query": "", "lang": "zz"},
                "_source": FIELDS}
        r = session.post(API, json=body, timeout=TIMEOUT)
        r.raise_for_status()
        hits = r.json()["hits"]
        total = hits["total"]["value"]
        rows = hits["hits"]
        if not rows:
            break
        offset += len(rows)
        for h in rows:
            p = h["_source"]
            m = re.search(r"jobId=(\d+)", p.get("url") or "")
            jid = m.group(1) if m else h["_id"]
            if jid in seen:
                continue
            seen.add(jid)
            out.append(job(ORG, jid, p.get("title", ""), p.get("url", ""),
                           location=p.get("field_keyword_19") or "",
                           grade=p.get("field_keyword_18") or "",
                           unit=p.get("field_keyword_08") or "",
                           posted=iso_date(p.get("dcdate") or ""),
                           description=p.get("description") or ""))
    if not out:
        raise RuntimeError("IBM search returned no postings")
    return roles(ORG, out)
