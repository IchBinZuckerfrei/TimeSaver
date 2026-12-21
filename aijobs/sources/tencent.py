"""Tencent (腾讯) - careers.tencent.com JSON API (tencentcareer/api/post/Query, 100 a page,
~1,900 experienced-hire roles in China and abroad; titles mostly Chinese). The list has the
responsibilities only; describe() adds the requirements from the posting's detail call."""
import re

from scraper.common import get, job, pmap

ORG = "Tencent"
API = "https://careers.tencent.com/tencentcareer/api/post/"
PER_PAGE = 100


def _page(n: int) -> dict:
    return get(API + "Query", params={"timestamp": "1", "pageIndex": n, "pageSize": PER_PAGE,
                                      "language": "zh-cn", "area": "cn"}).json()["Data"]


def _date(text: str) -> str:
    m = re.match(r"(\d{4})年(\d{1,2})月(\d{1,2})日", text or "")
    return "%s-%02d-%02d" % (m.group(1), int(m.group(2)), int(m.group(3))) if m else ""


def fetch():
    first = _page(1)
    total = first.get("Count") or 0
    pages = [first] + pmap(_page, range(2, -(-total // PER_PAGE) + 1), workers=4)
    out, seen = [], set()
    for d in pages:
        for p in d.get("Posts") or []:
            if p["PostId"] in seen:
                continue
            seen.add(p["PostId"])
            loc = ", ".join(x for x in (p.get("LocationName"), p.get("CountryName")) if x)
            unit = " · ".join(x for x in (p.get("BGName"), p.get("CategoryName"), p.get("ProductName")) if x)
            out.append(job(ORG, p["PostId"], p.get("RecruitPostName", ""),
                           "https://careers.tencent.com/jobdesc.html?postId=%s" % p["PostId"],
                           location=loc, unit=unit, posted=_date(p.get("LastUpdateTime"))))
    if len(out) < 0.9 * total:
        raise RuntimeError("read %d of %d jobs" % (len(out), total))
    return out


def describe(j: dict) -> str:
    d = get(API + "ByPostId", params={"timestamp": "1", "postId": j["id"].split(":", 1)[1],
                                      "language": "zh-cn"}).json().get("Data") or {}
    parts = [("岗位职责", d.get("Responsibility")), ("任职要求", d.get("Requirement")),
             ("工作经验", d.get("RequireWorkYearsName")), ("部门介绍", d.get("DepartmentIntroduction"))]
    return "\n\n".join("%s：\n%s" % (k, v) for k, v in parts if v)
